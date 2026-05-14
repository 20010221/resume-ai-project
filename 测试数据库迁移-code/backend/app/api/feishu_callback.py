import json
import hmac
import hashlib
import base64
import logging
from fastapi import APIRouter, HTTPException, Request, Depends
from fastapi.responses import JSONResponse
from app.database import supabase
from app.models.interview import Interview
from app.models.candidate import Candidate
from app.models.job import Job
from app.schemas.interview import InterviewUpdate
from app.services.feishu_card_service import feishu_card_service
from datetime import datetime

router = APIRouter()

logger = logging.getLogger(__name__)

FEISHU_VERIFICATION_TOKEN = ""


@router.post("/event/callback")
async def feishu_event_callback(request: Request):
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid request body")

    logger.info(f"收到飞书事件: {json.dumps(body, ensure_ascii=False)[:500]}")

    challenge = body.get("challenge")
    if challenge:
        return JSONResponse({"challenge": challenge})

    header = body.get("header", {})
    event_type = header.get("event_type", "")
    event_id = header.get("event_id", "")

    if event_type == "im.message.receive_v1":
        return await handle_message_event(body)
    elif event_type == "card.action.trigger":
        return await handle_card_action_event(body)
    else:
        logger.info(f"忽略的事件类型: {event_type}")
        return JSONResponse({"code": 0, "msg": "success"})


# ========== [START] AI卡片增强 - 筛选处理函数 2026-05-07 ==========
# 功能: 处理候选人筛选操作
# 回滚: 删除此函数即可恢复原状

async def process_candidate_screening(candidate_id_str: str, decision: str, operator_id: str, message_id: str):
    """处理候选人筛选操作"""
    try:
        candidate_id = int(candidate_id_str)
    except:
        logger.error(f"无效的候选人ID: {candidate_id_str}")
        return JSONResponse({"code": 400, "msg": "invalid candidate_id"})

    candidate = Candidate.get_by_id(candidate_id)
    if not candidate:
        return JSONResponse({"code": 404, "msg": "候选人不存在"})

    if candidate.status != "待筛选":
        return JSONResponse({"code": 400, "msg": f"候选人状态为{candidate.status}，不是待筛选"})

    if decision == "approve":
        Candidate.update_status(candidate_id, "通过初筛")
        action_text = "通过初筛"
    elif decision == "reject":
        Candidate.update_status(candidate_id, "待淘汰")
        action_text = "待淘汰"
    else:
        return JSONResponse({"code": 400, "msg": "invalid decision"})

    logger.info(f"飞书卡片筛选: candidate_id={candidate_id}, decision={decision}, operator={operator_id}")

    # 更新卡片状态
    try:
        await feishu_card_service.update_card_to_processed(message_id, action_text)
    except Exception as e:
        logger.warning(f"更新卡片状态失败: {e}")

    # 发送群聊通知
    job = Job.get_by_id(candidate.job_id) if candidate and candidate.job_id else None
    try:
        from app.services.webhook_service import webhook_service
        message = f"""📋 候选人筛选结果
候选人：{candidate.name}
岗位：{job.title if job else '未分配'}
结果：{action_text}
操作来源：飞书卡片"""
        await webhook_service.notify(message)
    except Exception as e:
        logger.error(f"发送筛选结果通知失败: {e}")

    return JSONResponse({"code": 0, "msg": "success"})

# ========== [END] AI卡片增强 - 筛选处理函数 ==========


async def handle_message_event(body: dict):
    event = body.get("event", {})
    message = event.get("message", {})
    sender = event.get("sender", {})

    sender_id = sender.get("sender_id", {})
    open_id = sender_id.get("open_id", "")

    logger.info(f"收到消息事件，发送者open_id: {open_id}")

    return JSONResponse({"code": 0, "msg": "success"})


async def handle_card_action_event(body: dict):
    event = body.get("event", {})
    action = event.get("action", {})
    value = action.get("value", {})
    token = event.get("token", "")
    operator = event.get("operator", {})
    operator_id = operator.get("user_id", "")
    user_id_type = operator.get("user_id_type", "open_id")

    action_tag = action.get("tag", "")
    option_value = action.get("option_value", "")
    form_value = action.get("form_value", {})

    logger.info(f"收到卡片回调，operator: {operator_id}, action_tag: {action_tag}, option_value: {option_value}, value: {json.dumps(value, ensure_ascii=False)}")
    logger.info(f"表单数据: {json.dumps(form_value, ensure_ascii=False)}")

    if isinstance(value, str):
        try:
            value = json.loads(value)
        except:
            value = {}

    action_type = value.get("action", "")
    interview_id_str = value.get("interview_id", "")

    # 优先从表单获取审批决定，其次从按钮value或option_value
    if isinstance(form_value, dict) and form_value.get("approval_decision"):
        decision = form_value.get("approval_decision")
    elif action_tag == "select_static":
        decision = option_value
    else:
        decision = value.get("decision", "")

    if action_type == "hr_approve":
        comment = form_value.get("hr_comment", "") or form_value.get("comment", "")
    elif action_type == "interviewer_approve":
        comment = form_value.get("interviewer_comment", "") or form_value.get("comment", "")
    elif action_type == "boss_approve":
        comment = form_value.get("boss_comment", "") or form_value.get("comment", "")
    else:
        comment = form_value.get("comment", "")

    logger.info(f"解析结果: action_type={action_type}, interview_id={interview_id_str}, decision={decision}, comment={comment}")

    # ========== [START] AI卡片增强 - 筛选回调处理 2026-05-07 ==========
    # 功能: 处理候选人筛选的卡片回调
    # 回滚: 删除此标记块内的代码即可恢复原状
    if action_type == "candidate_screening":
        candidate_id_str = value.get("candidate_id", "")
        screening_decision = form_value.get("screening_decision", "") if isinstance(form_value, dict) else ""
        return await process_candidate_screening(candidate_id_str, screening_decision, operator_id, body.get("message", {}).get("message_id", ""))
    # ========== [END] AI卡片增强 - 筛选回调处理 ==========

    try:
        interview_id = int(interview_id_str)
    except:
        logger.error(f"无效的面试ID: {interview_id_str}")
        return JSONResponse({"code": 400, "msg": "invalid interview_id"})

    if action_type == "hr_approve":
        return await process_hr_approval(interview_id, decision, comment, operator_id, body.get("message", {}).get("message_id", ""))
    elif action_type == "interviewer_approve":
        return await process_interviewer_approval(interview_id, decision, comment, operator_id, body.get("message", {}).get("message_id", ""))
    elif action_type == "boss_approve":
        return await process_boss_approval(interview_id, decision, comment, operator_id, body.get("message", {}).get("message_id", ""))
    else:
        logger.error(f"未知的审批类型: {action_type}")
        return JSONResponse({"code": 400, "msg": "unknown action"})


async def process_hr_approval(interview_id: int, decision: str, comment: str, operator_id: str, message_id: str):
    interview = Interview.get_by_id(interview_id)
    if not interview:
        return JSONResponse({"code": 404, "msg": "面试不存在"})

    if interview.approval_status != "pending_hr":
        action_text = "通过" if decision == "approve" else "驳回"
        card = feishu_card_service.build_card_processed_card(f"{action_text}")
        await feishu_card_service.update_card(message_id, card)
        return JSONResponse({"code": 200, "msg": "already processed"})

    if decision not in ("approve", "reject"):
        return JSONResponse({"code": 400, "msg": "invalid decision"})

    now = datetime.now().isoformat()

    # 使用面试记录中实际的HR名字，而不是固定文本
    hr_approver_name = interview.hr_name or "HR"

    if decision == "approve":
        update_data = InterviewUpdate(
            approval_status="pending_interviewer",
            hr_approved_by=hr_approver_name,
            hr_approved_at=now,
            hr_approval_comment=comment or ""
        )
        Interview.update(interview_id, update_data)
        Candidate.update_status(interview.candidate_id, "待面试官审批")

        candidate = Candidate.get_by_id(interview.candidate_id)
        job = Job.get_by_id(candidate.job_id) if candidate and candidate.job_id else None

        try:
            await feishu_card_service.send_interviewer_approval_notification(
                interview=interview,
                candidate=candidate,
                job=job,
                hr_approver=hr_approver_name,
                hr_comment=comment or ""
            )
        except Exception as e:
            logger.error(f"发送面试官审批通知失败: {e}")

        try:
            await feishu_card_service.update_card_to_processed(message_id, "已通过")
        except:
            pass

    else:
        update_data = InterviewUpdate(
            approval_status="rejected",
            result="面试未通过",
            hr_approved_by=hr_approver_name,
            hr_approved_at=now,
            hr_approval_comment=comment or ""
        )
        Interview.update(interview_id, update_data)
        Candidate.update_status(interview.candidate_id, "面试未通过")

        try:
            await feishu_card_service.update_card_to_rejected(message_id, comment)
        except:
            pass

    candidate = Candidate.get_by_id(interview.candidate_id)
    job = Job.get_by_id(candidate.job_id) if candidate and candidate.job_id else None

    try:
        await feishu_card_service.send_approval_result_notification(
            candidate_name=candidate.name if candidate else "未知",
            job_title=job.title if job else None,
            level="HR审批",
            action=decision,
            approver=hr_approver_name,
            comment=comment
        )
    except Exception as e:
        logger.error(f"发送审批结果通知失败: {e}")

    return JSONResponse({"code": 0, "msg": "success"})


async def process_interviewer_approval(interview_id: int, decision: str, comment: str, operator_id: str, message_id: str):
    interview = Interview.get_by_id(interview_id)
    if not interview:
        return JSONResponse({"code": 404, "msg": "面试不存在"})

    if interview.approval_status != "pending_interviewer":
        action_text = "通过" if decision == "approve" else "驳回"
        card = feishu_card_service.build_card_processed_card(f"{action_text}")
        await feishu_card_service.update_card(message_id, card)
        return JSONResponse({"code": 200, "msg": "already processed"})

    if decision not in ("approve", "reject"):
        return JSONResponse({"code": 400, "msg": "invalid decision"})

    now = datetime.now().isoformat()

    # 使用面试记录中实际的面试官名字，而不是固定文本
    interviewer_approver_name = interview.interviewer or "面试官"

    if decision == "approve":
        update_data = InterviewUpdate(
            approval_status="pending_boss",
            interviewer_approved_by=interviewer_approver_name,
            interviewer_approved_at=now,
            interviewer_approval_comment=comment or ""
        )
        Interview.update(interview_id, update_data)
        Candidate.update_status(interview.candidate_id, "待老板审批")

        candidate = Candidate.get_by_id(interview.candidate_id)
        job = Job.get_by_id(candidate.job_id) if candidate and candidate.job_id else None

        try:
            await feishu_card_service.send_boss_approval_notification(
                interview=interview,
                candidate=candidate,
                job=job,
                hr_approver=interview.hr_approved_by or "未知",
                hr_comment=interview.hr_approval_comment or "",
                interviewer_approver=interviewer_approver_name,
                interviewer_comment=comment or ""
            )
        except Exception as e:
            logger.error(f"发送老板审批通知失败: {e}")

        try:
            await feishu_card_service.update_card_to_processed(message_id, "已通过")
        except:
            pass

    else:
        update_data = InterviewUpdate(
            approval_status="rejected",
            result="面试未通过",
            interviewer_approved_by=interviewer_approver_name,
            interviewer_approved_at=now,
            interviewer_approval_comment=comment or ""
        )
        Interview.update(interview_id, update_data)
        Candidate.update_status(interview.candidate_id, "面试未通过")

        try:
            await feishu_card_service.update_card_to_rejected(message_id, comment)
        except:
            pass

    candidate = Candidate.get_by_id(interview.candidate_id)
    job = Job.get_by_id(candidate.job_id) if candidate and candidate.job_id else None

    try:
        await feishu_card_service.send_approval_result_notification(
            candidate_name=candidate.name if candidate else "未知",
            job_title=job.title if job else None,
            level="面试官审批",
            action=decision,
            approver=interviewer_approver_name,
            comment=comment
        )
    except Exception as e:
        logger.error(f"发送审批结果通知失败: {e}")

    return JSONResponse({"code": 0, "msg": "success"})


async def process_boss_approval(interview_id: int, decision: str, comment: str, operator_id: str, message_id: str):
    interview = Interview.get_by_id(interview_id)
    if not interview:
        return JSONResponse({"code": 404, "msg": "面试不存在"})

    if interview.approval_status != "pending_boss":
        action_text = "通过" if decision == "approve" else "驳回"
        card = feishu_card_service.build_card_processed_card(f"{action_text}")
        await feishu_card_service.update_card(message_id, card)
        return JSONResponse({"code": 200, "msg": "already processed"})

    if decision not in ("approve", "reject"):
        return JSONResponse({"code": 400, "msg": "invalid decision"})

    now = datetime.now().isoformat()

    if decision == "approve":
        update_data = InterviewUpdate(
            approval_status="approved",
            result="面试通过",
            boss_approved_by="老板(飞书审批)",
            boss_approved_at=now,
            boss_approval_comment=comment or ""
        )
        Interview.update(interview_id, update_data)
        Candidate.update_status(interview.candidate_id, "面试通过")

        try:
            await feishu_card_service.update_card_to_processed(message_id, "已通过")
        except:
            pass

    else:
        update_data = InterviewUpdate(
            approval_status="rejected",
            result="面试未通过",
            boss_approved_by="老板(飞书审批)",
            boss_approved_at=now,
            boss_approval_comment=comment or ""
        )
        Interview.update(interview_id, update_data)
        Candidate.update_status(interview.candidate_id, "面试未通过")

        try:
            await feishu_card_service.update_card_to_rejected(message_id, comment)
        except:
            pass

    candidate = Candidate.get_by_id(interview.candidate_id)
    job = Job.get_by_id(candidate.job_id) if candidate and candidate.job_id else None

    try:
        await feishu_card_service.send_approval_result_notification(
            candidate_name=candidate.name if candidate else "未知",
            job_title=job.title if job else None,
            level="老板审批",
            action=decision,
            approver="老板(飞书审批)",
            comment=comment
        )
    except Exception as e:
        logger.error(f"发送审批结果通知失败: {e}")

    return JSONResponse({"code": 0, "msg": "success"})
