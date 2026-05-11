from fastapi import APIRouter, HTTPException, Depends
from app.models.interview import Interview, _build_response_with_job_data
from app.models.candidate import Candidate
from app.models.job import Job
from app.schemas.interview import InterviewCreate, InterviewUpdate, InterviewResponse, InterviewApprovalCreate
from app.database import supabase
from app.websocket_manager import manager
from app.middleware.auth_middleware import require_role, require_access, can_view_compensation
from app.services.webhook_service import webhook_service
from app.services.feishu_card_service import feishu_card_service
from datetime import datetime
import logging
import copy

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


def _filter_compensation_fields(interview_response: dict, user_role: str, interview_id: int = None) -> dict:
    """根据用户角色过滤待遇信息"""
    can_view = can_view_compensation(user_role)
    interview_id_str = f" interview_id={interview_id}" if interview_id else ""
    logger.info(f"用户角色 {user_role}{interview_id_str} 访问面试，待遇信息{'已' if can_view else '未'}返回")
    
    if can_view:
        return interview_response
    
    filtered = copy.deepcopy(interview_response)
    if isinstance(filtered, dict):
        filtered.pop("salary_range", None)
    
    return filtered


@router.get("/")
async def get_interviews(
    confirmation_status: str = None,
    interview_format: str = None,
    interview_type: str = None,
    interview_status: str = None,
    reminder_enabled: bool = None,
    page: int = None,
    page_size: int = None,
    current_user=Depends(require_access(["director", "hr", "boss"]))
):
    user_role = current_user.get("role", "")
    include_salary = can_view_compensation(user_role)
    result = Interview.get_all(page=page, page_size=page_size)
    interviews = result["items"] if isinstance(result, dict) else result
    
    filtered_interviews = []
    for interview in interviews:
        interview_dict = interview.model_dump() if hasattr(interview, 'model_dump') else interview.dict()
        
        if confirmation_status and interview_dict.get("confirmation_status") != confirmation_status:
            continue
        if interview_format and interview_dict.get("interview_format") != interview_format:
            continue
        if interview_type and interview_dict.get("interview_type") != interview_type:
            continue
        if interview_status and interview_dict.get("interview_status") != interview_status:
            continue
        if reminder_enabled is not None and interview_dict.get("reminder_enabled") != reminder_enabled:
            continue
        
        if include_salary:
            candidate_id = interview_dict.get("candidate_id")
            if candidate_id:
                try:
                    candidate_resp = supabase.table("candidates").select("job_id").eq("id", candidate_id).execute()
                    if candidate_resp.data:
                        job_id = candidate_resp.data[0].get("job_id")
                        if job_id:
                            job_resp = supabase.table("jobs").select("salary_range").eq("id", job_id).execute()
                            if job_resp.data:
                                interview_dict["salary_range"] = job_resp.data[0].get("salary_range")
                except Exception as e:
                    logger.warning(f"获取岗位待遇信息失败: {e}")
        
        filtered_dict = _filter_compensation_fields(interview_dict, user_role)
        filtered_interviews.append(InterviewResponse(**filtered_dict))
    
    if isinstance(result, dict):
        return {
            "items": filtered_interviews,
            "total": result["total"],
            "page": result["page"],
            "page_size": result["page_size"]
        }
    return filtered_interviews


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
    
    interviews = Interview.get_by_approval_status(status)
    filtered_interviews = []
    for interview in interviews:
        interview_dict = interview.model_dump() if hasattr(interview, 'model_dump') else interview.dict()
        filtered_dict = _filter_compensation_fields(interview_dict, role)
        filtered_interviews.append(InterviewResponse(**filtered_dict))
    
    return filtered_interviews


def _enrich_interview_with_compensation(interview_id: int, user_role: str) -> dict:
    """获取面试详情并关联待遇信息（如果需要）"""
    interview = Interview.get_by_id(interview_id)
    if not interview:
        return None
    
    interview_dict = interview.model_dump() if hasattr(interview, 'model_dump') else interview.dict()
    
    if can_view_compensation(user_role):
        candidate_id = interview_dict.get("candidate_id")
        if candidate_id:
            try:
                candidate_resp = supabase.table("candidates").select("job_id").eq("id", candidate_id).execute()
                if candidate_resp.data:
                    job_id = candidate_resp.data[0].get("job_id")
                    if job_id:
                        job_resp = supabase.table("jobs").select("salary_range").eq("id", job_id).execute()
                        if job_resp.data:
                            interview_dict["salary_range"] = job_resp.data[0].get("salary_range")
            except Exception as e:
                logger.warning(f"获取岗位待遇信息失败 interview_id={interview_id}: {e}")
    
    return _filter_compensation_fields(interview_dict, user_role, interview_id)


@router.get("/{interview_id}", response_model=InterviewResponse)
async def get_interview(interview_id: int, current_user=Depends(require_access(["director", "hr", "boss"]))):
    user_role = current_user.get("role", "")
    interview_dict = _enrich_interview_with_compensation(interview_id, user_role)
    if not interview_dict:
        raise HTTPException(status_code=404, detail="面试不存在")
    return interview_dict


@router.post("/", response_model=InterviewResponse)
async def create_interview(interview: InterviewCreate, current_user=Depends(require_access(["hr", "director"]))):
    candidate = Candidate.get_by_id(interview.candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="候选人不存在")

    if candidate.status in ["待淘汰", "面试通过", "面试未通过", "待HR审批", "待面试官审批", "待老板审批"]:
        raise HTTPException(status_code=400, detail=f"该候选人状态为'{candidate.status}'，不允许安排面试")

    if candidate.job_id:
        job = Job.get_by_id(candidate.job_id)
        if job:
            interview_type = interview.interview_type or "初试"
            if job.interview_rounds == "only_initial" and interview_type == "复试":
                raise HTTPException(status_code=400, detail="该岗位仅需要初试，不需要安排复试")
            if job.interview_rounds == "initial_and_retest" and interview_type == "复试":
                candidate_interviews = Interview.get_by_candidate_id(interview.candidate_id)
                has_passed_initial = any(
                    i.approval_status == "approved" and i.interview_type == "初试"
                    for i in candidate_interviews
                )
                if not has_passed_initial:
                    raise HTTPException(status_code=400, detail="初试未通过，不能安排复试")

    existing = Interview.get_by_candidate_id(interview.candidate_id)
    old_interviewer = None
    interviewer_display = interview.interviewers[0] if interview.interviewers else interview.interviewer

    if existing:
        pending = [e for e in existing if not e.result]
        same_type_pending = [e for e in pending if e.interview_type == (interview.interview_type or "初试")]
        if same_type_pending:
            old_interviewer = same_type_pending[0].interviewer
            update_data = InterviewUpdate(
                interviewers=interview.interviewers if interview.interviewers else None,
                interviewer=interview.interviewer if not interview.interviewers else None,
                interview_date=interview.interview_date or None,
                interview_type=interview.interview_type or None,
                interview_format=interview.interview_format or None,
                meeting_link=interview.meeting_link or None,
            )
            if interview.hr_name:
                update_data.hr_name = interview.hr_name
            else:
                hr_name = current_user.get("display_name") or current_user.get("username", "HR")
                if hr_name:
                    update_data.hr_name = hr_name
            updated = Interview.update(same_type_pending[0].id, update_data)
            if interviewer_display:
                status = get_interview_status_by_time(interview.interview_date)
                Candidate.update_status(interview.candidate_id, status)
            await manager.broadcast("interview_updated", {"id": same_type_pending[0].id, "candidate_id": interview.candidate_id})

            if interviewer_display and interviewer_display != old_interviewer:
                job = Job.get_by_id(candidate.job_id) if candidate.job_id else None
                await webhook_service.notify_interview_change(
                    candidate_name=candidate.name,
                    job_title=job.title if job else None,
                    old_interviewer=old_interviewer,
                    new_interviewer=interviewer_display,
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
    if interviewer_display:
        status = get_interview_status_by_time(interview.interview_date)
        Candidate.update_status(interview.candidate_id, status)
    await manager.broadcast("interview_created", {"id": result.id, "candidate_id": interview.candidate_id})

    if interviewer_display and interview.interview_date:
        job = Job.get_by_id(candidate.job_id) if candidate.job_id else None
        await webhook_service.notify_interview_change(
            candidate_name=candidate.name,
            job_title=job.title if job else None,
            old_interviewer=None,
            new_interviewer=interviewer_display,
            interview_date=interview.interview_date,
            interview_type=interview.interview_type,
            operator=current_user.get("username", "系统")
        )

        try:
            await feishu_card_service.send_interview_scheduled_notification(
                candidate=candidate,
                job=job,
                interviewer_name=interviewer_display,
                interview_date=interview.interview_date,
                interview_type=interview.interview_type
            )
        except Exception as e:
            logger.warning(f"发送面试安排通知失败: {e}")

    return result


@router.put("/{interview_id}", response_model=InterviewResponse)
async def update_interview(interview_id: int, interview: InterviewUpdate, current_user=Depends(require_access(["hr", "director", "boss"]))):
    logger.info(f"[调试] 更新面试请求 - ID: {interview_id}, 用户: {current_user.get('username')}")
    logger.info(f"[调试] 更新字段: {interview.model_dump(exclude_unset=True)}")
    
    old_interview = Interview.get_by_id(interview_id)
    if not old_interview:
        raise HTTPException(status_code=404, detail="面试不存在")
    old_interviewer = old_interview.interviewer if old_interview else None

    if interview.result and old_interview.approval_status and old_interview.approval_status not in ("approved", "rejected", None):
        raise HTTPException(status_code=400, detail="该面试正在审批流程中，不能修改面试结果")

    updated_interview = Interview.update(interview_id, interview)
    if not updated_interview:
        raise HTTPException(status_code=404, detail="面试不存在")
    
    logger.info(f"[调试] 更新后的面试状态: {updated_interview.interview_status}")

    if interview.confirmation_status == "已取消" and old_interview.confirmation_status != "已取消":
        restore_data = {
            "confirmation_status": "待确认",
            "approval_status": None,
            "result": None,
            "cancel_reason": None,
            "hr_approved_by": None,
            "hr_approved_at": None,
            "hr_approval_comment": None,
            "interviewer_approved_by": None,
            "interviewer_approved_at": None,
            "interviewer_approval_comment": None,
            "boss_approved_by": None,
            "boss_approved_at": None,
            "boss_approval_comment": None,
            "onboarding_date": None,
        }
        cancel_response = supabase.table("interviews").update(restore_data).eq("id", interview_id).execute()
        if cancel_response.data:
            updated_interview = Interview._row_to_response(cancel_response.data[0])
        else:
            updated_interview = Interview.get_by_id(interview_id)

        Candidate.update_status(updated_interview.candidate_id, "通过初筛")

    if interview.result:
        candidate = Candidate.get_by_id(updated_interview.candidate_id)
        if interview.result == "面试未通过":
            Candidate.update_status(updated_interview.candidate_id, "面试未通过")
            approval_update = InterviewUpdate(approval_status="rejected")
            Interview.update(interview_id, approval_update)
            updated_interview = Interview.get_by_id(interview_id)
        elif interview.result in ("面试通过", "待定"):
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

    new_status = "pending_interviewer" if approval.action == "approve" else "rejected"
    check = supabase.table("interviews").update({"approval_status": new_status}).eq("id", interview_id).eq("approval_status", "pending_hr").execute()
    if not check.data:
        raise HTTPException(status_code=409, detail="该审批已被其他用户处理，请刷新页面")

    now = datetime.now().isoformat()
    display_name = interview.hr_name or current_user.get("display_name") or current_user.get("username", "HR")
    
    logger.info(f"[调试] HR审批 - 使用姓名: {display_name}, 面试记录HR: {interview.hr_name}")

    if approval.action == "approve":
        update_data = InterviewUpdate(
            approval_status="pending_interviewer",
            hr_approved_by=display_name,
            hr_approved_at=now,
            hr_approval_comment=approval.comment or ""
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
                hr_comment=approval.comment or ""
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
                hr_comment=approval.comment or ""
            )
        except Exception as e:
            logger.warning(f"发送面试官审批卡片通知失败: {e}")
    else:
        update_data = InterviewUpdate(
            approval_status="rejected",
            result="面试未通过",
            hr_approved_by=display_name,
            hr_approved_at=now,
            hr_approval_comment=approval.comment or ""
        )
        Interview.update(interview_id, update_data)
        Candidate.update_status(interview.candidate_id, "面试未通过")

    candidate = Candidate.get_by_id(interview.candidate_id)
    job = Job.get_by_id(candidate.job_id) if candidate and candidate.job_id else None

    try:
        await webhook_service.notify_approval_result(
            candidate_name=candidate.name if candidate else "未知",
            job_title=job.title if job else None,
            approval_level="HR审批",
            action=approval.action,
            approver=display_name,
            comment=approval.comment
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

    new_status = "pending_boss" if approval.action == "approve" else "rejected"
    check = supabase.table("interviews").update({"approval_status": new_status}).eq("id", interview_id).eq("approval_status", "pending_interviewer").execute()
    if not check.data:
        raise HTTPException(status_code=409, detail="该审批已被其他用户处理，请刷新页面")

    now = datetime.now().isoformat()
    display_name = interview.interviewer or current_user.get("display_name") or current_user.get("username", "面试官")

    if approval.action == "approve":
        update_data = InterviewUpdate(
            approval_status="pending_boss",
            interviewer_approved_by=display_name,
            interviewer_approved_at=now,
            interviewer_approval_comment=approval.comment or ""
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
                interviewer_comment=approval.comment or ""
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
                interviewer_comment=approval.comment or ""
            )
        except Exception as e:
            logger.warning(f"发送老板审批卡片通知失败: {e}")
    else:
        update_data = InterviewUpdate(
            approval_status="rejected",
            result="面试未通过",
            interviewer_approved_by=display_name,
            interviewer_approved_at=now,
            interviewer_approval_comment=approval.comment or ""
        )
        Interview.update(interview_id, update_data)
        Candidate.update_status(interview.candidate_id, "面试未通过")

    candidate = Candidate.get_by_id(interview.candidate_id)
    job = Job.get_by_id(candidate.job_id) if candidate and candidate.job_id else None

    try:
        await webhook_service.notify_approval_result(
            candidate_name=candidate.name if candidate else "未知",
            job_title=job.title if job else None,
            approval_level="面试官审批",
            action=approval.action,
            approver=display_name,
            comment=approval.comment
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

    new_status = "approved" if approval.action == "approve" else "rejected"
    check = supabase.table("interviews").update({"approval_status": new_status}).eq("id", interview_id).eq("approval_status", "pending_boss").execute()
    if not check.data:
        raise HTTPException(status_code=409, detail="该审批已被其他用户处理，请刷新页面")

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


@router.put("/{interview_id}/withdraw", response_model=InterviewResponse)
async def withdraw_interview(interview_id: int, current_user=Depends(require_access(["hr", "boss"]))):
    interview = Interview.get_by_id(interview_id)
    if not interview:
        raise HTTPException(status_code=404, detail="面试不存在")

    restore_data = {
        "confirmation_status": "待确认",
        "approval_status": None,
        "result": None,
        "cancel_reason": None,
        "hr_approved_by": None,
        "hr_approved_at": None,
        "hr_approval_comment": None,
        "interviewer_approved_by": None,
        "interviewer_approved_at": None,
        "interviewer_approval_comment": None,
        "boss_approved_by": None,
        "boss_approved_at": None,
        "boss_approval_comment": None,
        "onboarding_date": None,
    }
    response = supabase.table("interviews").update(restore_data).eq("id", interview_id).execute()
    if response.data:
        updated_interview = Interview._row_to_response(response.data[0])
    else:
        updated_interview = Interview.get_by_id(interview_id)

    Candidate.update_status(updated_interview.candidate_id, "通过初筛")

    await manager.broadcast("interview_updated", {"id": interview_id, "candidate_id": updated_interview.candidate_id})
    return updated_interview


@router.delete("/{interview_id}")
async def delete_interview(interview_id: int, current_user=Depends(require_access(["hr"]))):
    interview = Interview.get_by_id(interview_id)
    if not interview:
        raise HTTPException(status_code=404, detail="面试不存在")

    if interview.confirmation_status != "已取消" and interview.approval_status and interview.approval_status not in ("approved", "rejected", None):
        raise HTTPException(status_code=400, detail="该面试正在审批流程中，不能删除")

    success = Interview.delete(interview_id)
    if not success:
        raise HTTPException(status_code=404, detail="面试不存在")
    await manager.broadcast("interview_deleted", {"id": interview_id})
    return {"message": "面试删除成功"}
