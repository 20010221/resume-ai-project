from fastapi import APIRouter, HTTPException, Depends
from app.models.db_repository import InterviewRepo, CandidateRepo, JobRepo
from app.models.interview import InterviewModel
from app.models.candidate import CandidateModel
from app.models.job import JobModel
from app.schemas.interview import InterviewCreate, InterviewUpdate, InterviewResponse, InterviewApprovalCreate
from app.websocket_manager import manager
from app.middleware.auth_middleware import require_role, require_access
from app.services.webhook_service import webhook_service
from app.services.feishu_card_service import feishu_card_service
from datetime import datetime
import logging

router = APIRouter()
logger = logging.getLogger(__name__)


def _interview_to_dict(i: InterviewModel) -> dict:
    return {
        "id": i.id,
        "candidate_id": i.candidate_id,
        "interviewer": i.interviewer,
        "interview_date": i.interview_date,
        "interview_type": i.interview_type,
        "feedback": i.feedback,
        "result": i.result,
        "rejection_reason": i.rejection_reason,
        "rejection_details": i.rejection_details,
        "onboarding_date": i.onboarding_date,
        "approval_status": i.approval_status,
        "hr_name": i.hr_name,
        "hr_approved_by": i.hr_approved_by,
        "hr_approved_at": i.hr_approved_at,
        "hr_approval_comment": i.hr_approval_comment,
        "interviewer_approved_by": i.interviewer_approved_by,
        "interviewer_approved_at": i.interviewer_approved_at,
        "interviewer_approval_comment": i.interviewer_approval_comment,
        "boss_approved_by": i.boss_approved_by,
        "boss_approved_at": i.boss_approved_at,
        "boss_approval_comment": i.boss_approval_comment,
        "reminder_enabled": i.reminder_enabled,
        "reminder_date": i.reminder_date,
        "created_at": i.created_at.isoformat() if i.created_at else None,
    }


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
    interviews = await InterviewRepo.get_all()
    return [_interview_to_dict(i) for i in interviews]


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
    interviews = await InterviewRepo.get_by_approval_status(status)
    return [_interview_to_dict(i) for i in interviews]


@router.get("/{interview_id}", response_model=InterviewResponse)
async def get_interview(interview_id: int, current_user=Depends(require_access(["director", "hr", "boss"]))):
    interview = await InterviewRepo.get_by_id(interview_id)
    if not interview:
        raise HTTPException(status_code=404, detail="面试不存在")
    return _interview_to_dict(interview)


@router.post("/", response_model=InterviewResponse)
async def create_interview(interview: InterviewCreate, current_user=Depends(require_access(["hr", "director"]))):
    candidate = await CandidateRepo.get_by_id(interview.candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="候选人不存在")

    if candidate.status in ["待淘汰", "面试通过", "面试未通过", "待HR审批", "待面试官审批", "待老板审批"]:
        raise HTTPException(status_code=400, detail=f"该候选人状态为'{candidate.status}'，不允许安排面试")

    existing = await InterviewRepo.get_by_candidate_id(interview.candidate_id)
    old_interviewer = None

    if existing:
        pending = [e for e in existing if not e.result]
        if pending:
            old_interviewer = pending[0].interviewer
            update_data = {}
            if interview.interviewer: update_data["interviewer"] = interview.interviewer
            if interview.interview_date: update_data["interview_date"] = interview.interview_date
            if interview.interview_type: update_data["interview_type"] = interview.interview_type
            if interview.hr_name:
                update_data["hr_name"] = interview.hr_name
            else:
                hr_name = current_user.get("display_name") or current_user.get("username", "HR")
                if hr_name:
                    update_data["hr_name"] = hr_name
            updated = await InterviewRepo.update(pending[0].id, update_data)
            if interview.interviewer:
                status = get_interview_status_by_time(interview.interview_date)
                await CandidateRepo.update_status(interview.candidate_id, status)
            await manager.broadcast("interview_updated", {"id": pending[0].id, "candidate_id": interview.candidate_id})

            if interview.interviewer and interview.interviewer != old_interviewer:
                job = await JobRepo.get_by_id(candidate.job_id) if candidate.job_id else None
                await webhook_service.notify_interview_change(
                    candidate_name=candidate.name,
                    job_title=job.title if job else None,
                    old_interviewer=old_interviewer,
                    new_interviewer=interview.interviewer,
                    interview_date=interview.interview_date,
                    interview_type=interview.interview_type,
                    operator=current_user.get("username", "系统")
                )

            return _interview_to_dict(updated) if updated else {}

    data = {
        "candidate_id": interview.candidate_id,
        "interviewer": interview.interviewer,
        "interview_date": interview.interview_date,
        "interview_type": interview.interview_type,
    }
    hr_name = interview.hr_name or current_user.get("display_name") or current_user.get("username", "HR")
    if hr_name:
        data["hr_name"] = hr_name
    result = await InterviewRepo.create(data)
    if interview.interviewer:
        status = get_interview_status_by_time(interview.interview_date)
        await CandidateRepo.update_status(interview.candidate_id, status)
    await manager.broadcast("interview_created", {"id": result.id, "candidate_id": interview.candidate_id})

    if interview.interviewer and interview.interview_date:
        job = await JobRepo.get_by_id(candidate.job_id) if candidate.job_id else None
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

    return _interview_to_dict(result)


@router.put("/{interview_id}", response_model=InterviewResponse)
async def update_interview(interview_id: int, interview: InterviewUpdate, current_user=Depends(require_access(["hr", "director", "boss"]))):
    old_interview = await InterviewRepo.get_by_id(interview_id)
    if not old_interview:
        raise HTTPException(status_code=404, detail="面试不存在")
    old_interviewer = old_interview.interviewer if old_interview else None

    if interview.result and old_interview.approval_status and old_interview.approval_status not in ("approved", "rejected", None):
        raise HTTPException(status_code=400, detail="该面试正在审批流程中，不能修改面试结果")

    update_data = {k: v for k, v in interview.model_dump(exclude_none=True).items() if v is not None}
    updated_interview = await InterviewRepo.update(interview_id, update_data)
    if not updated_interview:
        raise HTTPException(status_code=404, detail="面试不存在")

    if interview.result:
        if interview.result == "面试未通过":
            await CandidateRepo.update_status(updated_interview.candidate_id, "面试未通过")
            await InterviewRepo.update(interview_id, {"approval_status": "rejected"})
            updated_interview = await InterviewRepo.get_by_id(interview_id)
        elif interview.result in ("面试通过", "待定"):
            await CandidateRepo.update_status(updated_interview.candidate_id, "待HR审批")
            await InterviewRepo.update(interview_id, {"approval_status": "pending_hr"})
            updated_interview = await InterviewRepo.get_by_id(interview_id)
    elif interview.interview_date is not None:
        status = get_interview_status_by_time(interview.interview_date)
        await CandidateRepo.update_status(updated_interview.candidate_id, status)

        if status == "面试中":
            try:
                if "T" in interview.interview_date:
                    interview_time = datetime.strptime(interview.interview_date.replace("T", " ").split(".")[0], "%Y-%m-%d %H:%M:%S")
                else:
                    interview_time = datetime.strptime(interview.interview_date, "%Y-%m-%d %H:%M")

                now = datetime.now()
                if now >= interview_time:
                    await CandidateRepo.update_status(updated_interview.candidate_id, "待HR审批")
                    await InterviewRepo.update(interview_id, {"approval_status": "pending_hr", "result": "待定"})
                    updated_interview = await InterviewRepo.get_by_id(interview_id)
            except Exception as e:
                logger.error(f"处理面试时间调整失败: {e}", exc_info=True)

    if updated_interview.approval_status == "pending_hr":
        candidate = await CandidateRepo.get_by_id(updated_interview.candidate_id)
        job = await JobRepo.get_by_id(candidate.job_id) if candidate and candidate.job_id else None

        try:
            await webhook_service.notify_hr_approval_required(
                candidate_name=candidate.name if candidate else "未知",
                job_title=job.title if job else None,
                interviewer=updated_interview.interviewer,
                interview_result=updated_interview.result or "待填写",
                feedback=updated_interview.feedback or "",
                hr_name=updated_interview.hr_name
            )
        except Exception as e:
            logger.error(f"发送群聊通知失败: {e}", exc_info=True)

        try:
            await feishu_card_service.send_hr_approval_notification(
                interview=updated_interview,
                candidate=candidate,
                job=job
            )
        except Exception as e:
            logger.error(f"发送个人卡片通知失败: {e}", exc_info=True)

    if interview.interviewer and interview.interviewer != old_interviewer:
        candidate = await CandidateRepo.get_by_id(updated_interview.candidate_id)
        job = await JobRepo.get_by_id(candidate.job_id) if candidate and candidate.job_id else None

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
    return _interview_to_dict(updated_interview)


@router.put("/{interview_id}/hr-approval", response_model=InterviewResponse)
async def hr_approve(interview_id: int, approval: InterviewApprovalCreate, current_user=Depends(require_access(["hr"]))):
    interview = await InterviewRepo.get_by_id(interview_id)
    if not interview:
        raise HTTPException(status_code=404, detail="面试不存在")

    if interview.approval_status != "pending_hr":
        raise HTTPException(status_code=400, detail="该面试不在HR审批状态")

    if approval.action not in ("approve", "reject"):
        raise HTTPException(status_code=400, detail="审批操作无效，请使用approve或reject")

    now = datetime.now().isoformat()
    display_name = interview.hr_name or current_user.get("display_name") or current_user.get("username", "HR")

    if approval.action == "approve":
        update_data = {
            "approval_status": "pending_interviewer",
            "hr_approved_by": display_name,
            "hr_approved_at": now,
            "hr_approval_comment": approval.comment or ""
        }
        await InterviewRepo.update(interview_id, update_data)
        await CandidateRepo.update_status(interview.candidate_id, "待面试官审批")

        candidate = await CandidateRepo.get_by_id(interview.candidate_id)
        job = await JobRepo.get_by_id(candidate.job_id) if candidate and candidate.job_id else None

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
            logger.error(f"发送面试官审批通知失败: {e}", exc_info=True)

        try:
            updated_interview = await InterviewRepo.get_by_id(interview_id)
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
        update_data = {
            "approval_status": "rejected",
            "result": "面试未通过",
            "hr_approved_by": display_name,
            "hr_approved_at": now,
            "hr_approval_comment": approval.comment or ""
        }
        await InterviewRepo.update(interview_id, update_data)
        await CandidateRepo.update_status(interview.candidate_id, "面试未通过")

    candidate = await CandidateRepo.get_by_id(interview.candidate_id)
    job = await JobRepo.get_by_id(candidate.job_id) if candidate and candidate.job_id else None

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
    result = await InterviewRepo.get_by_id(interview_id)
    return _interview_to_dict(result)


@router.put("/{interview_id}/interviewer-approval", response_model=InterviewResponse)
async def interviewer_approve(interview_id: int, approval: InterviewApprovalCreate, current_user=Depends(require_access(["director"]))):
    interview = await InterviewRepo.get_by_id(interview_id)
    if not interview:
        raise HTTPException(status_code=404, detail="面试不存在")

    if interview.approval_status != "pending_interviewer":
        raise HTTPException(status_code=400, detail="该面试不在面试官审批状态")

    if approval.action not in ("approve", "reject"):
        raise HTTPException(status_code=400, detail="审批操作无效，请使用approve或reject")

    now = datetime.now().isoformat()
    display_name = interview.interviewer or current_user.get("display_name") or current_user.get("username", "面试官")

    if approval.action == "approve":
        update_data = {
            "approval_status": "pending_boss",
            "interviewer_approved_by": display_name,
            "interviewer_approved_at": now,
            "interviewer_approval_comment": approval.comment or ""
        }
        await InterviewRepo.update(interview_id, update_data)
        await CandidateRepo.update_status(interview.candidate_id, "待老板审批")

        candidate = await CandidateRepo.get_by_id(interview.candidate_id)
        job = await JobRepo.get_by_id(candidate.job_id) if candidate and candidate.job_id else None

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
        update_data = {
            "approval_status": "rejected",
            "result": "面试未通过",
            "interviewer_approved_by": display_name,
            "interviewer_approved_at": now,
            "interviewer_approval_comment": approval.comment or ""
        }
        await InterviewRepo.update(interview_id, update_data)
        await CandidateRepo.update_status(interview.candidate_id, "面试未通过")

    candidate = await CandidateRepo.get_by_id(interview.candidate_id)
    job = await JobRepo.get_by_id(candidate.job_id) if candidate and candidate.job_id else None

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
    result = await InterviewRepo.get_by_id(interview_id)
    return _interview_to_dict(result)


@router.put("/{interview_id}/boss-approval", response_model=InterviewResponse)
async def boss_approve(interview_id: int, approval: InterviewApprovalCreate, current_user=Depends(require_role("boss"))):
    interview = await InterviewRepo.get_by_id(interview_id)
    if not interview:
        raise HTTPException(status_code=404, detail="面试不存在")

    if interview.approval_status != "pending_boss":
        raise HTTPException(status_code=400, detail="该面试不在老板审批状态")

    if approval.action not in ("approve", "reject"):
        raise HTTPException(status_code=400, detail="审批操作无效，请使用approve或reject")

    now = datetime.now().isoformat()
    display_name = current_user.get("display_name") or current_user.get("username", "老板")

    if approval.action == "approve":
        update_data = {
            "approval_status": "approved",
            "result": "面试通过",
            "boss_approved_by": display_name,
            "boss_approved_at": now,
            "boss_approval_comment": approval.comment or ""
        }
        await InterviewRepo.update(interview_id, update_data)
        await CandidateRepo.update_status(interview.candidate_id, "面试通过")
    else:
        update_data = {
            "approval_status": "rejected",
            "result": "面试未通过",
            "boss_approved_by": display_name,
            "boss_approved_at": now,
            "boss_approval_comment": approval.comment or ""
        }
        await InterviewRepo.update(interview_id, update_data)
        await CandidateRepo.update_status(interview.candidate_id, "面试未通过")

    candidate = await CandidateRepo.get_by_id(interview.candidate_id)
    job = await JobRepo.get_by_id(candidate.job_id) if candidate and candidate.job_id else None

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
    result = await InterviewRepo.get_by_id(interview_id)
    return _interview_to_dict(result)


@router.delete("/{interview_id}")
async def delete_interview(interview_id: int, current_user=Depends(require_access(["hr"]))):
    interview = await InterviewRepo.get_by_id(interview_id)
    if not interview:
        raise HTTPException(status_code=404, detail="面试不存在")

    if interview.approval_status and interview.approval_status not in ("approved", "rejected", None):
        raise HTTPException(status_code=400, detail="该面试正在审批流程中，不能删除")

    await InterviewRepo.delete(interview_id)
    await manager.broadcast("interview_deleted", {"id": interview_id})
    return {"message": "面试删除成功"}
