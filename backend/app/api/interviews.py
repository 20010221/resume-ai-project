from fastapi import APIRouter, HTTPException, Depends
from app.models.interview import Interview
from app.models.candidate import Candidate
from app.models.job import Job
from app.schemas.interview import InterviewCreate, InterviewUpdate, InterviewResponse, InterviewApprovalCreate, WithdrawRequest
from app.websocket_manager import manager
from app.middleware.auth_middleware import require_role, require_access
from app.services.webhook_service import webhook_service
from app.services.feishu_card_service import feishu_card_service
from datetime import datetime
import logging

router = APIRouter()
logger = logging.getLogger(__name__)


def get_interview_status_by_time(interview_date):
    if not interview_date:
        return "已安排面试"
    try:
        scheduled_time = datetime.strptime(interview_date, "%Y-%m-%d %H:%M")
        now = datetime.now()
        return "面试中" if scheduled_time <= now else "已安排面试"
    except:
        return "已安排面试"


@router.get("/", response_model=list[InterviewResponse])
async def get_interviews(current_user=Depends(require_access(["director", "hr", "boss"]))):
    return Interview.get_all()


@router.get("/pending-approvals", response_model=list[InterviewResponse])
async def get_pending_approvals(current_user=Depends(require_access(["hr", "director", "boss"]))):
    role = current_user.get("role", "")
    if role in ("boss", "admin"):
        status = "pending_boss"
    elif role == "director":
        status = "pending_interviewer"
    elif role == "hr":
        status = "pending_hr"
    else:
        return []
    return Interview.get_by_approval_status(status)


@router.get("/{interview_id}", response_model=InterviewResponse)
async def get_interview(interview_id: int, current_user=Depends(require_access(["director", "hr", "boss"]))):
    interview = Interview.get_by_id(interview_id)
    if not interview:
        raise HTTPException(status_code=404, detail="面试不存在")
    return interview


@router.post("/", response_model=InterviewResponse)
async def create_interview(interview: InterviewCreate, current_user=Depends(require_access(["hr", "director"]))):
    candidate = Candidate.get_by_id(interview.candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="候选人不存在")

    if candidate.status in ["待淘汰", "面试通过", "面试未通过"]:
        raise HTTPException(status_code=400, detail=f"该候选人状态为'{candidate.status}'，不允许安排面试")

    existing = Interview.get_by_candidate_id(interview.candidate_id)
    old_interviewer = None

    if existing:
        pending = [e for e in existing if not e.result]
        if pending:
            old_interviewer = pending[0].interviewer
            update_data = InterviewUpdate(
                interviewer=interview.interviewer or None,
                interview_date=interview.interview_date or None,
                interview_type=interview.interview_type or None,
            )
            if interview.hr_name:
                update_data.hr_name = interview.hr_name
            else:
                hr_name = current_user.get("display_name") or current_user.get("username", "HR")
                if hr_name:
                    update_data.hr_name = hr_name
            updated = Interview.update(pending[0].id, update_data)
            if interview.interviewer:
                status = get_interview_status_by_time(interview.interview_date)
                Candidate.update_status(interview.candidate_id, status)
            await manager.broadcast("interview_updated", {"id": pending[0].id, "candidate_id": interview.candidate_id})

            if interview.interviewer and interview.interviewer != old_interviewer:
                job = Job.get_by_id(candidate.job_id) if candidate.job_id else None
                await webhook_service.notify_interview_change(
                    candidate_name=candidate.name,
                    job_title=job.title if job else None,
                    old_interviewer=old_interviewer,
                    new_interviewer=interview.interviewer,
                    interview_date=interview.interview_date,
                    interview_type=interview.interview_type,
                    operator=current_user.get("username", "系统")
                )

            return updated

    result = Interview.create(interview)
    if not result.hr_name:
        hr_name = interview.hr_name or current_user.get("display_name") or current_user.get("username", "HR")
        if hr_name:
            Interview.update(result.id, InterviewUpdate(hr_name=hr_name))
            result = Interview.get_by_id(result.id)
    if interview.interviewer:
        status = get_interview_status_by_time(interview.interview_date)
        Candidate.update_status(interview.candidate_id, status)
    await manager.broadcast("interview_created", {"id": result.id, "candidate_id": interview.candidate_id})

    if interview.interviewer and interview.interview_date:
        job = Job.get_by_id(candidate.job_id) if candidate.job_id else None
        await webhook_service.notify_interview_change(
            candidate_name=candidate.name,
            job_title=job.title if job else None,
            old_interviewer=None,
            new_interviewer=interview.interviewer,
            interview_date=interview.interview_date,
            interview_type=interview.interview_type,
            operator=current_user.get("username", "系统")
        )

        try:
            await feishu_card_service.send_interview_scheduled_notification(
                candidate=candidate,
                job=job,
                interviewer_name=interview.interviewer,
                interview_date=interview.interview_date,
                interview_type=interview.interview_type
            )
        except Exception as e:
            logger.warning(f"发送面试安排通知失败: {e}")

    return result


@router.put("/{interview_id}", response_model=InterviewResponse)
async def update_interview(interview_id: int, interview: InterviewUpdate, current_user=Depends(require_access(["hr", "director", "boss"]))):
    old_interview = Interview.get_by_id(interview_id)
    if not old_interview:
        raise HTTPException(status_code=404, detail="面试不存在")
    old_interviewer = old_interview.interviewer if old_interview else None

    if interview.result and old_interview.approval_status and old_interview.approval_status not in ("approved", "rejected", None):
        raise HTTPException(status_code=400, detail="该面试正在审批流程中，不能修改面试结果")

    updated_interview = Interview.update(interview_id, interview)
    if not updated_interview:
        raise HTTPException(status_code=404, detail="面试不存在")

    if interview.result:
        candidate = Candidate.get_by_id(updated_interview.candidate_id)
        job = Job.get_by_id(candidate.job_id) if candidate and candidate.job_id else None
        needs_retest = job.interview_rounds == "initial_and_retest" if job else False
        is_initial = updated_interview.interview_round == "初试" if updated_interview.interview_round else True

        if interview.result == "面试未通过":
            Candidate.update_status(updated_interview.candidate_id, "面试未通过")
            approval_update = InterviewUpdate(approval_status="rejected")
            Interview.update(interview_id, approval_update)
            updated_interview = Interview.get_by_id(interview_id)
        elif interview.result == "面试通过":
            if needs_retest and is_initial:
                Candidate.update_status(updated_interview.candidate_id, "待复试")
                approval_update = InterviewUpdate(retest_status="待复试", approval_status="approved")
                Interview.update(interview_id, approval_update)
                updated_interview = Interview.get_by_id(interview_id)
                logger.info(f"初试通过且需要复试，候选人状态更新为待复试: candidate_id={candidate.id}, interview_id={interview_id}")
            else:
                Candidate.update_status(updated_interview.candidate_id, "待HR审批")
                approval_update = InterviewUpdate(approval_status="pending_hr", retest_status="已复试" if not is_initial else None)
                Interview.update(interview_id, approval_update)
                updated_interview = Interview.get_by_id(interview_id)
        elif interview.result == "待定":
            if needs_retest and is_initial:
                Candidate.update_status(updated_interview.candidate_id, "待复试")
                approval_update = InterviewUpdate(retest_status="待复试", approval_status="approved")
                Interview.update(interview_id, approval_update)
                updated_interview = Interview.get_by_id(interview_id)
            else:
                Candidate.update_status(updated_interview.candidate_id, "待HR审批")
                approval_update = InterviewUpdate(approval_status="pending_hr")
                Interview.update(interview_id, approval_update)
                updated_interview = Interview.get_by_id(interview_id)
    elif interview.interview_date is not None:
        status = get_interview_status_by_time(interview.interview_date)
        logger.info(f"[调试] 面试时间调整: interview_date={interview.interview_date}, status={status}")
        Candidate.update_status(updated_interview.candidate_id, status)
        
        if status == "面试中":
            try:
                if "T" in interview.interview_date:
                    interview_time = datetime.strptime(interview.interview_date.replace("T", " ").split(".")[0], "%Y-%m-%d %H:%M:%S")
                else:
                    interview_time = datetime.strptime(interview.interview_date, "%Y-%m-%d %H:%M")
                
                now = datetime.now()
                logger.info(f"[调试] 时间比较: 当前时间={now}, 面试时间={interview_time}, 已过={now >= interview_time}")
                
                if now >= interview_time:
                    logger.info(f"[调试] 面试时间已过，准备进入审批流程")
                    Candidate.update_status(updated_interview.candidate_id, "待HR审批")
                    approval_update = InterviewUpdate(approval_status="pending_hr", result="待定")
                    Interview.update(interview_id, approval_update)
                    updated_interview = Interview.get_by_id(interview_id)
                    logger.info(f"[调试] 已更新审批状态: approval_status={updated_interview.approval_status}, result={updated_interview.result}")
            except Exception as e:
                logger.error(f"[调试] 处理面试时间调整失败: {e}", exc_info=True)

    if updated_interview.approval_status == "pending_hr":
        logger.info(f"[调试] 检测到待HR审批状态，准备发送通知")
        candidate = Candidate.get_by_id(updated_interview.candidate_id)
        job = Job.get_by_id(candidate.job_id) if candidate and candidate.job_id else None
        
        logger.info(f"[调试] 候选人信息: name={candidate.name if candidate else '未知'}, job={job.title if job else '未分配'}")
        logger.info(f"[调试] 面试信息: interviewer={updated_interview.interviewer}, result={updated_interview.result}, hr_name={updated_interview.hr_name}")

        try:
            logger.info(f"[调试] 开始发送群聊通知...")
            await webhook_service.notify_hr_approval_required(
                candidate_name=candidate.name if candidate else "未知",
                job_title=job.title if job else None,
                interviewer=updated_interview.interviewer,
                interview_result=updated_interview.result or "待填写",
                feedback=updated_interview.feedback or "",
                hr_name=updated_interview.hr_name
            )
            logger.info(f"[调试] 群聊通知发送完成")
        except Exception as e:
            logger.error(f"[调试] 发送群聊通知失败: {e}", exc_info=True)

        try:
            logger.info(f"[调试] 开始发送个人卡片通知...")
            await feishu_card_service.send_hr_approval_notification(
                interview=updated_interview,
                candidate=candidate,
                job=job
            )
            logger.info(f"[调试] 个人卡片通知发送完成")
        except Exception as e:
            logger.error(f"[调试] 发送个人卡片通知失败: {e}", exc_info=True)

    if interview.interviewer and interview.interviewer != old_interviewer:
        candidate = Candidate.get_by_id(updated_interview.candidate_id)
        job = Job.get_by_id(candidate.job_id) if candidate and candidate.job_id else None

        await webhook_service.notify_interview_change(
            candidate_name=candidate.name if candidate else "未知",
            job_title=job.title if job else None,
            old_interviewer=old_interviewer,
            new_interviewer=interview.interviewer,
            interview_date=interview.interview_date or updated_interview.interview_date,
            interview_type=interview.interview_type or updated_interview.interview_type,
            operator=current_user.get("username", "系统")
        )

        try:
            await feishu_card_service.send_interview_scheduled_notification(
                candidate=candidate,
                job=job,
                interviewer_name=interview.interviewer,
                interview_date=interview.interview_date or updated_interview.interview_date,
                interview_type=interview.interview_type or updated_interview.interview_type
            )
        except Exception as e:
            logger.warning(f"发送面试安排变更通知失败: {e}")

    if interview.onboarding_date is not None:
        if old_interview.approval_status != "approved":
            raise HTTPException(status_code=400, detail="只有老板审批通过后才能填写入职时间")

    await manager.broadcast("interview_updated", {"id": interview_id, "candidate_id": updated_interview.candidate_id})
    return updated_interview


@router.put("/{interview_id}/hr-approval", response_model=InterviewResponse)
async def hr_approve(interview_id: int, approval: InterviewApprovalCreate, current_user=Depends(require_access(["hr"]))):
    interview = Interview.get_by_id(interview_id)
    if not interview:
        raise HTTPException(status_code=404, detail="面试不存在")

    if interview.approval_status != "pending_hr":
        raise HTTPException(status_code=400, detail="该面试不在HR审批状态")

    if approval.action not in ("approve", "reject"):
        raise HTTPException(status_code=400, detail="审批操作无效，请使用approve或reject")

    now = datetime.now().isoformat()
    display_name = interview.hr_name or current_user.get("display_name") or current_user.get("username", "HR")

    logger.info(f"[调试] HR审批 - 使用姓名: {display_name}, 面试记录HR: {interview.hr_name}")

    if approval.action == "approve":
        if not approval.hr_comment:
            raise HTTPException(status_code=400, detail="面试待遇情况为必填项")
        update_data = InterviewUpdate(
            approval_status="pending_interviewer",
            hr_approved_by=display_name,
            hr_approved_at=now,
            hr_approval_comment=approval.hr_comment
        )
        Interview.update(interview_id, update_data)
        Candidate.update_status(interview.candidate_id, "待面试官审批")

        candidate = Candidate.get_by_id(interview.candidate_id)
        job = Job.get_by_id(candidate.job_id) if candidate and candidate.job_id else None

        try:
            await webhook_service.notify_interviewer_approval_required(
                candidate_name=candidate.name if candidate else "未知",
                job_title=job.title if job else None,
                interviewer=interview.interviewer,
                interview_result=interview.result or "待定",
                feedback=interview.feedback or "",
                hr_approver=display_name,
                hr_comment=approval.hr_comment or ""
            )
        except Exception as e:
            logger.error(f"[调试] 发送面试官审批通知失败: {e}", exc_info=True)

        try:
            updated_interview = Interview.get_by_id(interview_id)
            await feishu_card_service.send_interviewer_approval_notification(
                interview=updated_interview,
                candidate=candidate,
                job=job,
                hr_approver=display_name,
                hr_comment=approval.hr_comment or ""
            )
        except Exception as e:
            logger.warning(f"发送面试官审批卡片通知失败: {e}")
    else:
        if not approval.hr_comment:
            raise HTTPException(status_code=400, detail="面试待遇情况为必填项")
        update_data = InterviewUpdate(
            approval_status="rejected",
            result="面试未通过",
            hr_approved_by=display_name,
            hr_approved_at=now,
            hr_approval_comment=approval.hr_comment
        )
        Interview.update(interview_id, update_data)
        Candidate.update_status(interview.candidate_id, "已面试")

    candidate = Candidate.get_by_id(interview.candidate_id)
    job = Job.get_by_id(candidate.job_id) if candidate and candidate.job_id else None

    try:
        await webhook_service.notify_approval_result(
            candidate_name=candidate.name if candidate else "未知",
            job_title=job.title if job else None,
            approval_level="HR审批",
            action=approval.action,
            approver=display_name,
            comment=approval.hr_comment
        )
    except Exception as e:
        pass

    await manager.broadcast("interview_approval_updated", {"id": interview_id, "candidate_id": interview.candidate_id, "action": approval.action, "level": "hr"})
    return Interview.get_by_id(interview_id)


@router.put("/{interview_id}/interviewer-approval", response_model=InterviewResponse)
async def interviewer_approve(interview_id: int, approval: InterviewApprovalCreate, current_user=Depends(require_access(["director"]))):
    interview = Interview.get_by_id(interview_id)
    if not interview:
        raise HTTPException(status_code=404, detail="面试不存在")

    if interview.approval_status != "pending_interviewer":
        raise HTTPException(status_code=400, detail="该面试不在面试官审批状态")

    if approval.action not in ("approve", "reject"):
        raise HTTPException(status_code=400, detail="审批操作无效，请使用approve或reject")

    now = datetime.now().isoformat()
    display_name = interview.interviewer or current_user.get("display_name") or current_user.get("username", "面试官")

    if approval.action == "approve":
        if not approval.interviewer_comment:
            raise HTTPException(status_code=400, detail="面试官感受为必填项")

        candidate = Candidate.get_by_id(interview.candidate_id)
        job = Job.get_by_id(candidate.job_id) if candidate and candidate.job_id else None
        needs_retest = job.interview_rounds == "initial_and_retest" if job else False
        is_initial = interview.interview_round == "初试" if interview.interview_round else True

        if needs_retest and is_initial:
            update_data = InterviewUpdate(
                approval_status="approved",
                interviewer_approved_by=display_name,
                interviewer_approved_at=now,
                interviewer_approval_comment=approval.interviewer_comment,
                retest_status="待复试"
            )
            Interview.update(interview_id, update_data)
            Candidate.update_status(interview.candidate_id, "待复试")
        else:
            update_data = InterviewUpdate(
                approval_status="pending_boss",
                interviewer_approved_by=display_name,
                interviewer_approved_at=now,
                interviewer_approval_comment=approval.interviewer_comment
            )
            Interview.update(interview_id, update_data)
            Candidate.update_status(interview.candidate_id, "待老板审批")

            candidate = Candidate.get_by_id(interview.candidate_id)
            job = Job.get_by_id(candidate.job_id) if candidate and candidate.job_id else None

            try:
                await webhook_service.notify_boss_approval_required(
                    candidate_name=candidate.name if candidate else "未知",
                    job_title=job.title if job else None,
                    interviewer=interview.interviewer,
                    interview_result=interview.result or "待定",
                    feedback=interview.feedback or "",
                    hr_approver=interview.hr_approved_by or "未知",
                    hr_comment=interview.hr_approval_comment or "",
                    interviewer_approver=display_name,
                    interviewer_comment=approval.interviewer_comment or ""
                )
            except Exception as e:
                pass

            try:
                await feishu_card_service.send_boss_approval_notification(
                    interview=interview,
                    candidate=candidate,
                    job=job,
                    hr_approver=interview.hr_approved_by or "未知",
                    hr_comment=interview.hr_approval_comment or "",
                    interviewer_approver=display_name,
                    interviewer_comment=approval.interviewer_comment or ""
                )
            except Exception as e:
                logger.warning(f"发送老板审批卡片通知失败: {e}")
    else:
        if not approval.interviewer_comment:
            raise HTTPException(status_code=400, detail="面试官感受为必填项")
        update_data = InterviewUpdate(
            approval_status="rejected",
            result="面试未通过",
            interviewer_approved_by=display_name,
            interviewer_approved_at=now,
            interviewer_approval_comment=approval.interviewer_comment
        )
        Interview.update(interview_id, update_data)
        Candidate.update_status(interview.candidate_id, "已面试")

    candidate = Candidate.get_by_id(interview.candidate_id)
    job = Job.get_by_id(candidate.job_id) if candidate and candidate.job_id else None

    try:
        await webhook_service.notify_approval_result(
            candidate_name=candidate.name if candidate else "未知",
            job_title=job.title if job else None,
            approval_level="面试官审批",
            action=approval.action,
            approver=display_name,
            comment=approval.interviewer_comment
        )
    except Exception as e:
        pass

    await manager.broadcast("interview_approval_updated", {"id": interview_id, "candidate_id": interview.candidate_id, "action": approval.action, "level": "interviewer"})
    return Interview.get_by_id(interview_id)


@router.put("/{interview_id}/boss-approval", response_model=InterviewResponse)
async def boss_approve(interview_id: int, approval: InterviewApprovalCreate, current_user=Depends(require_role("boss"))):
    interview = Interview.get_by_id(interview_id)
    if not interview:
        raise HTTPException(status_code=404, detail="面试不存在")

    if interview.approval_status != "pending_boss":
        raise HTTPException(status_code=400, detail="该面试不在老板审批状态")

    if approval.action not in ("approve", "reject"):
        raise HTTPException(status_code=400, detail="审批操作无效，请使用approve或reject")

    now = datetime.now().isoformat()
    display_name = current_user.get("display_name") or current_user.get("username", "老板")

    if approval.action == "approve":
        update_data = InterviewUpdate(
            approval_status="approved",
            result="面试通过",
            boss_approved_by=display_name,
            boss_approved_at=now,
            boss_approval_comment=approval.comment or ""
        )
        Interview.update(interview_id, update_data)
        Candidate.update_status(interview.candidate_id, "面试通过")
    else:
        update_data = InterviewUpdate(
            approval_status="rejected",
            result="面试未通过",
            boss_approved_by=display_name,
            boss_approved_at=now,
            boss_approval_comment=approval.comment or ""
        )
        Interview.update(interview_id, update_data)
        Candidate.update_status(interview.candidate_id, "面试未通过")

    candidate = Candidate.get_by_id(interview.candidate_id)
    job = Job.get_by_id(candidate.job_id) if candidate and candidate.job_id else None

    try:
        await webhook_service.notify_approval_result(
            candidate_name=candidate.name if candidate else "未知",
            job_title=job.title if job else None,
            approval_level="老板审批",
            action=approval.action,
            approver=display_name,
            comment=approval.comment
        )
    except Exception as e:
        pass

    await manager.broadcast("interview_approval_updated", {"id": interview_id, "candidate_id": interview.candidate_id, "action": approval.action, "level": "boss"})
    return Interview.get_by_id(interview_id)


@router.put("/{interview_id}/withdraw")
async def withdraw_interview(
    interview_id: int,
    withdraw_data: WithdrawRequest,
    current_user=Depends(require_access(["hr", "director", "boss"]))
):
    """撤回面试申请"""
    interview = Interview.get_by_id(interview_id)
    if not interview:
        raise HTTPException(status_code=404, detail="面试不存在")

    if interview.approval_status == "approved":
        raise HTTPException(status_code=400, detail="该面试已审批通过，无法撤回")

    update_data = InterviewUpdate(
        result=None,
        approval_status=None,
        retest_status=None,
        interview_round="初试",
        interview_type="初试",
        hr_approved_by=None,
        hr_approved_at=None,
        hr_approval_comment=None,
        interviewer_approved_by=None,
        interviewer_approved_at=None,
        interviewer_approval_comment=None,
        boss_approved_by=None,
        boss_approved_at=None,
        boss_approval_comment=None,
        status_note=withdraw_data.cancel_reason or "面试已撤回"
    )
    Interview.update(interview_id, update_data)

    Candidate.update_status(interview.candidate_id, "待安排面试")

    candidate = Candidate.get_by_id(interview.candidate_id)
    job = Job.get_by_id(candidate.job_id) if candidate and candidate.job_id else None

    try:
        await webhook_service.notify_approval_result(
            candidate_name=candidate.name if candidate else "未知",
            job_title=job.title if job else None,
            approval_level="面试撤回",
            action="withdraw",
            approver=current_user.get("display_name") or current_user.get("username", "系统"),
            comment=withdraw_data.cancel_reason
        )
    except Exception as e:
        logger.warning(f"发送面试撤回通知失败: {e}")

    await manager.broadcast("interview_updated", {
        "id": interview_id,
        "candidate_id": interview.candidate_id,
        "action": "withdraw"
    })

    logger.info(f"面试 {interview_id} 已撤回，候选人状态重置为'待安排面试'")
    return {"message": "面试已撤回", "interview_id": interview_id}


@router.delete("/{interview_id}")
async def delete_interview(interview_id: int, current_user=Depends(require_access(["hr"]))):
    interview = Interview.get_by_id(interview_id)
    if not interview:
        raise HTTPException(status_code=404, detail="面试不存在")

    if interview.approval_status and interview.approval_status not in ("approved", "rejected", None):
        raise HTTPException(status_code=400, detail="该面试正在审批流程中，不能删除")

    success = Interview.delete(interview_id)
    if not success:
        raise HTTPException(status_code=404, detail="面试不存在")
    await manager.broadcast("interview_deleted", {"id": interview_id})
    return {"message": "面试删除成功"}


@router.post("/{interview_id}/schedule-retest")
async def schedule_retest(
    interview_id: int,
    retest_data: InterviewCreate,
    current_user=Depends(require_access(["hr", "director"]))
):
    """
    安排复试
    1. 更新原面试记录的 retest_status 为"已复试"
    2. 创建新的面试记录（interview_round="复试"）
    3. 候选人状态更新为"已安排面试"
    """
    original_interview = Interview.get_by_id(interview_id)
    if not original_interview:
        raise HTTPException(status_code=404, detail="原面试记录不存在")

    if original_interview.retest_status and original_interview.retest_status != "待复试":
        raise HTTPException(status_code=400, detail="该面试不是待复试状态，无法安排复试")

    candidate = Candidate.get_by_id(original_interview.candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="候选人不存在")

    Interview.update(interview_id, InterviewUpdate(retest_status="已复试", approval_status="approved"))

    retest_interview = InterviewCreate(
        candidate_id=original_interview.candidate_id,
        hr_name=retest_data.hr_name or original_interview.hr_name,
        interviewer=retest_data.interviewer,
        interview_date=retest_data.interview_date,
        interview_type="复试",
        interview_format=retest_data.interview_format or "线下",
        interview_round="复试",
        interview_status="待安排",
        confirmation_status="待确认"
    )
    new_interview = Interview.create(retest_interview)

    Candidate.update_status(candidate.id, "已安排面试")

    logger.info(f"安排复试成功: 原面试ID={interview_id}, 新面试ID={new_interview.id}, 候选人ID={candidate.id}, 操作人={current_user.get('email')}")

    await manager.broadcast("interview_created", {"id": new_interview.id, "candidate_id": candidate.id})
    await manager.broadcast("candidate_updated", {"id": candidate.id, "status": "已安排面试"})

    return {
        "message": "复试安排成功",
        "original_interview_id": interview_id,
        "retest_interview": new_interview
    }
