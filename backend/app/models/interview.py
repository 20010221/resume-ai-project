import logging
from app.database import supabase
from app.schemas.interview import InterviewCreate, InterviewUpdate, InterviewResponse

logger = logging.getLogger(__name__)


def _build_response_with_job_data(interview_row, include_salary: bool = True):
    """构建面试响应，关联job表获取待遇信息"""
    approval_status = None
    hr_name = None
    hr_approved_by = None
    hr_approved_at = None
    hr_approval_comment = None
    interviewer_approved_by = None
    interviewer_approved_at = None
    interviewer_approval_comment = None
    boss_approved_by = None
    boss_approved_at = None
    boss_approval_comment = None
    candidate_id = None
    interview_status = None
    reminder_enabled = None
    reminder_date = None
    status_note = None
    available_time_note = None

    if isinstance(interview_row, dict):
        approval_status = interview_row.get("approval_status")
        hr_name = interview_row.get("hr_name")
        hr_approved_by = interview_row.get("hr_approved_by")
        hr_approved_at = interview_row.get("hr_approved_at")
        hr_approval_comment = interview_row.get("hr_approval_comment")
        interviewer_approved_by = interview_row.get("interviewer_approved_by")
        interviewer_approved_at = interview_row.get("interviewer_approved_at")
        interviewer_approval_comment = interview_row.get("interviewer_approval_comment")
        boss_approved_by = interview_row.get("boss_approved_by")
        boss_approved_at = interview_row.get("boss_approved_at")
        boss_approval_comment = interview_row.get("boss_approval_comment")
        candidate_id = interview_row.get("candidate_id")
        interview_status = interview_row.get("interview_status")
        reminder_enabled = interview_row.get("reminder_enabled")
        reminder_date = interview_row.get("reminder_date")
        status_note = interview_row.get("status_note")
        available_time_note = interview_row.get("available_time_note")
    else:
        keys = interview_row.keys() if hasattr(interview_row, 'keys') else []
        approval_status = interview_row["approval_status"] if "approval_status" in keys else None
        hr_name = interview_row["hr_name"] if "hr_name" in keys else None
        hr_approved_by = interview_row["hr_approved_by"] if "hr_approved_by" in keys else None
        hr_approved_at = interview_row["hr_approved_at"] if "hr_approved_at" in keys else None
        hr_approval_comment = interview_row["hr_approval_comment"] if "hr_approval_comment" in keys else None
        interviewer_approved_by = interview_row["interviewer_approved_by"] if "interviewer_approved_by" in keys else None
        interviewer_approved_at = interview_row["interviewer_approved_at"] if "interviewer_approved_at" in keys else None
        interviewer_approval_comment = interview_row["interviewer_approval_comment"] if "interviewer_approval_comment" in keys else None
        boss_approved_by = interview_row["boss_approved_by"] if "boss_approved_by" in keys else None
        boss_approved_at = interview_row["boss_approved_at"] if "boss_approved_at" in keys else None
        boss_approval_comment = interview_row["boss_approval_comment"] if "boss_approval_comment" in keys else None
        candidate_id = interview_row["candidate_id"] if "candidate_id" in keys else None
        interview_status = interview_row["interview_status"] if "interview_status" in keys else None
        reminder_enabled = interview_row["reminder_enabled"] if "reminder_enabled" in keys else None
        reminder_date = interview_row["reminder_date"] if "reminder_date" in keys else None
        status_note = interview_row["status_note"] if "status_note" in keys else None
        available_time_note = interview_row["available_time_note"] if "available_time_note" in keys else None

    salary_range = None
    if include_salary and candidate_id:
        try:
            candidate_resp = supabase.table("candidates").select("job_id").eq("id", candidate_id).execute()
            if candidate_resp.data:
                job_id = candidate_resp.data[0].get("job_id")
                if job_id:
                    job_resp = supabase.table("jobs").select("salary_range").eq("id", job_id).execute()
                    if job_resp.data:
                        salary_range = job_resp.data[0].get("salary_range")
        except Exception as e:
            logger.warning(f"获取岗位待遇信息失败: {e}")

    def _get_val(key, default=None):
        if isinstance(interview_row, dict):
            return interview_row.get(key, default)
        return interview_row[key] if key in (interview_row.keys() if hasattr(interview_row, 'keys') else []) else default

    interviewers = _get_val("interviewers")
    if not interviewers:
        interviewer_val = _get_val("interviewer")
        interviewers = [interviewer_val] if interviewer_val else None

    base_data = {
        "id": _get_val("id"),
        "candidate_id": _get_val("candidate_id"),
        "interviewer": _get_val("interviewer"),
        "interviewers": interviewers,
        "interview_date": _get_val("interview_date"),
        "interview_type": _get_val("interview_type", "初试"),
        "interview_format": _get_val("interview_format", "线下"),
        "meeting_link": _get_val("meeting_link"),
        "cancel_reason": _get_val("cancel_reason"),
        "confirmation_status": _get_val("confirmation_status", "待确认"),
        "feedback": _get_val("feedback"),
        "result": _get_val("result"),
        "rejection_reason": _get_val("rejection_reason"),
        "rejection_details": _get_val("rejection_details"),
        "onboarding_date": _get_val("onboarding_date"),
        "approval_status": approval_status,
        "hr_name": hr_name,
        "hr_approved_by": hr_approved_by,
        "hr_approved_at": hr_approved_at,
        "hr_approval_comment": hr_approval_comment,
        "interviewer_approved_by": interviewer_approved_by,
        "interviewer_approved_at": interviewer_approved_at,
        "interviewer_approval_comment": interviewer_approval_comment,
        "boss_approved_by": boss_approved_by,
        "boss_approved_at": boss_approved_at,
        "boss_approval_comment": boss_approval_comment,
        "salary_range": salary_range,
        "interview_status": interview_status if interview_status is not None else '待安排',
        "reminder_enabled": reminder_enabled if reminder_enabled is not None else False,
        "reminder_date": reminder_date,
        "status_note": status_note,
        "available_time_note": available_time_note,
    }

    return InterviewResponse(**base_data)


class Interview:
    @staticmethod
    def _row_to_response(interview):
        approval_status = None
        hr_name = None
        hr_approved_by = None
        hr_approved_at = None
        hr_approval_comment = None
        interviewer_approved_by = None
        interviewer_approved_at = None
        interviewer_approval_comment = None
        boss_approved_by = None
        boss_approved_at = None
        boss_approval_comment = None

        def _get_val(key, default=None):
            if isinstance(interview, dict):
                return interview.get(key, default)
            return interview[key] if key in (interview.keys() if hasattr(interview, 'keys') else []) else default

        if isinstance(interview, dict):
            approval_status = interview.get("approval_status")
            hr_name = interview.get("hr_name")
            hr_approved_by = interview.get("hr_approved_by")
            hr_approved_at = interview.get("hr_approved_at")
            hr_approval_comment = interview.get("hr_approval_comment")
            interviewer_approved_by = interview.get("interviewer_approved_by")
            interviewer_approved_at = interview.get("interviewer_approved_at")
            interviewer_approval_comment = interview.get("interviewer_approval_comment")
            boss_approved_by = interview.get("boss_approved_by")
            boss_approved_at = interview.get("boss_approved_at")
            boss_approval_comment = interview.get("boss_approval_comment")
        else:
            keys = interview.keys() if hasattr(interview, 'keys') else []
            approval_status = interview["approval_status"] if "approval_status" in keys else None
            hr_name = interview["hr_name"] if "hr_name" in keys else None
            hr_approved_by = interview["hr_approved_by"] if "hr_approved_by" in keys else None
            hr_approved_at = interview["hr_approved_at"] if "hr_approved_at" in keys else None
            hr_approval_comment = interview["hr_approval_comment"] if "hr_approval_comment" in keys else None
            interviewer_approved_by = interview["interviewer_approved_by"] if "interviewer_approved_by" in keys else None
            interviewer_approved_at = interview["interviewer_approved_at"] if "interviewer_approved_at" in keys else None
            interviewer_approval_comment = interview["interviewer_approval_comment"] if "interviewer_approval_comment" in keys else None
            boss_approved_by = interview["boss_approved_by"] if "boss_approved_by" in keys else None
            boss_approved_at = interview["boss_approved_at"] if "boss_approved_at" in keys else None
            boss_approval_comment = interview["boss_approval_comment"] if "boss_approval_comment" in keys else None

        interviewers = _get_val("interviewers")
        if not interviewers:
            interviewer_val = _get_val("interviewer")
            interviewers = [interviewer_val] if interviewer_val else None

        return InterviewResponse(
            id=_get_val("id"),
            candidate_id=_get_val("candidate_id"),
            interviewer=_get_val("interviewer"),
            interviewers=interviewers,
            interview_date=_get_val("interview_date"),
            interview_type=_get_val("interview_type", "初试"),
            interview_format=_get_val("interview_format", "线下"),
            meeting_link=_get_val("meeting_link"),
            cancel_reason=_get_val("cancel_reason"),
            confirmation_status=_get_val("confirmation_status", "待确认"),
            feedback=_get_val("feedback"),
            result=_get_val("result"),
            rejection_reason=_get_val("rejection_reason"),
            rejection_details=_get_val("rejection_details"),
            onboarding_date=_get_val("onboarding_date"),
            approval_status=approval_status,
            hr_name=hr_name,
            hr_approved_by=hr_approved_by,
            hr_approved_at=hr_approved_at,
            hr_approval_comment=hr_approval_comment,
            interviewer_approved_by=interviewer_approved_by,
            interviewer_approved_at=interviewer_approved_at,
            interviewer_approval_comment=interviewer_approval_comment,
            boss_approved_by=boss_approved_by,
            boss_approved_at=boss_approved_at,
            boss_approval_comment=boss_approval_comment,
            interview_status=_get_val("interview_status", "待安排"),
            reminder_enabled=_get_val("reminder_enabled", False),
            reminder_date=_get_val("reminder_date"),
            status_note=_get_val("status_note"),
            available_time_note=_get_val("available_time_note"),
        )

    @staticmethod
    def get_all(page: int = None, page_size: int = None):
        try:
            query = supabase.table("interviews").select("*", count="exact").order("interview_date", desc=True)
            if page is not None and page_size is not None:
                start = (page - 1) * page_size
                end = start + page_size - 1
                query = query.range(start, end)
            response = query.execute()
            total = response.count if hasattr(response, 'count') and response.count is not None else len(response.data)
            logger.info(f"从Supabase获取面试列表成功，共{total}条，当前页{page}条数{len(response.data)}")
            return {
                "items": [Interview._row_to_response(i) for i in response.data],
                "total": total,
                "page": page,
                "page_size": page_size
            }
        except Exception as e:
            logger.error(f"从Supabase获取面试列表失败: {str(e)}")
            raise Exception(f"获取面试列表失败: {str(e)}")

    @staticmethod
    def get_by_id(interview_id):
        try:
            response = supabase.table("interviews").select("*").eq("id", interview_id).execute()
            if not response.data:
                return None
            logger.info(f"从Supabase获取面试ID={interview_id}成功")
            return Interview._row_to_response(response.data[0])
        except Exception as e:
            logger.error(f"从Supabase获取面试ID={interview_id}失败: {str(e)}")
            raise Exception(f"获取面试详情失败: {str(e)}")

    @staticmethod
    def create(interview: InterviewCreate):
        try:
            interviewer_value = None
            if interview.interviewers and len(interview.interviewers) > 0:
                interviewer_value = "、".join(interview.interviewers)
            elif interview.interviewer:
                interviewer_value = interview.interviewer

            data = {
                "candidate_id": interview.candidate_id,
                "hr_name": interview.hr_name,
                "interviewer": interviewer_value,
                "interviewers": interview.interviewers if interview.interviewers else None,
                "interview_date": interview.interview_date,
                "interview_type": interview.interview_type or "初试",
                "interview_format": interview.interview_format,
                "meeting_link": interview.meeting_link,
                "cancel_reason": interview.cancel_reason,
                "confirmation_status": interview.confirmation_status,
                "feedback": interview.feedback,
                "result": interview.result,
                "rejection_reason": interview.rejection_reason,
                "rejection_details": interview.rejection_details,
                "onboarding_date": interview.onboarding_date,
                "interview_status": interview.interview_status,
                "reminder_enabled": interview.reminder_enabled,
                "reminder_date": interview.reminder_date,
                "status_note": interview.status_note,
                "available_time_note": interview.available_time_note,
            }
            response = supabase.table("interviews").insert(data).execute()
            if response.data:
                logger.info(f"在Supabase创建面试成功，ID={response.data[0]['id']}")
                return Interview._row_to_response(response.data[0])
            return None
        except Exception as e:
            logger.error(f"在Supabase创建面试失败: {str(e)}")
            raise Exception(f"创建面试失败: {str(e)}")

    @staticmethod
    def update(interview_id, interview: InterviewUpdate):
        try:
            update_data = {}

            if interview.interviewers is not None and len(interview.interviewers) > 0:
                update_data["interviewer"] = "、".join(interview.interviewers)
                update_data["interviewers"] = interview.interviewers
            elif interview.interviewer is not None:
                update_data["interviewer"] = interview.interviewer

            field_map = {
                "interviewers": interview.interviewers,
                "interview_date": interview.interview_date,
                "interview_type": interview.interview_type,
                "interview_format": interview.interview_format,
                "meeting_link": interview.meeting_link,
                "cancel_reason": interview.cancel_reason,
                "confirmation_status": interview.confirmation_status,
                "feedback": interview.feedback,
                "result": interview.result,
                "rejection_reason": interview.rejection_reason,
                "rejection_details": interview.rejection_details,
                "onboarding_date": interview.onboarding_date,
                "approval_status": interview.approval_status,
                "hr_name": interview.hr_name,
                "hr_approved_by": interview.hr_approved_by,
                "hr_approved_at": interview.hr_approved_at,
                "hr_approval_comment": interview.hr_approval_comment,
                "interviewer_approved_by": interview.interviewer_approved_by,
                "interviewer_approved_at": interview.interviewer_approved_at,
                "interviewer_approval_comment": interview.interviewer_approval_comment,
                "boss_approved_by": interview.boss_approved_by,
                "boss_approved_at": interview.boss_approved_at,
                "boss_approval_comment": interview.boss_approval_comment,
                "interview_status": interview.interview_status,
                "reminder_enabled": interview.reminder_enabled,
                "reminder_date": interview.reminder_date,
                "status_note": interview.status_note,
                "available_time_note": interview.available_time_note,
            }

            for field, value in field_map.items():
                if value is not None:
                    update_data[field] = value

            if not update_data:
                return Interview.get_by_id(interview_id)

            response = supabase.table("interviews").update(update_data).eq("id", interview_id).execute()
            if response.data:
                logger.info(f"在Supabase更新面试成功，ID={interview_id}")
                return Interview._row_to_response(response.data[0])
            return None
        except Exception as e:
            logger.error(f"在Supabase更新面试失败: {str(e)}")
            raise Exception(f"更新面试失败: {str(e)}")

    @staticmethod
    def delete(interview_id):
        try:
            response = supabase.table("interviews").delete().eq("id", interview_id).execute()
            logger.info(f"在Supabase删除面试成功，ID={interview_id}")
            return len(response.data) > 0
        except Exception as e:
            logger.error(f"在Supabase删除面试失败: {str(e)}")
            raise Exception(f"删除面试失败: {str(e)}")

    @staticmethod
    def get_by_candidate_id(candidate_id):
        try:
            response = supabase.table("interviews").select("*").eq("candidate_id", candidate_id).execute()
            if not response.data:
                return []
            logger.info(f"从Supabase获取候选人面试记录成功，候选人ID={candidate_id}，共{len(response.data)}条")
            return [Interview._row_to_response(i) for i in response.data]
        except Exception as e:
            logger.error(f"从Supabase获取候选人面试记录失败: {str(e)}")
            raise Exception(f"获取面试记录失败: {str(e)}")

    @staticmethod
    def get_by_approval_status(status):
        try:
            response = supabase.table("interviews").select("*").eq("approval_status", status).order("interview_date", desc=True).execute()
            logger.info(f"从Supabase获取审批状态={status}的面试列表成功，共{len(response.data)}条")
            return [Interview._row_to_response(i) for i in response.data]
        except Exception as e:
            logger.error(f"从Supabase获取审批状态面试列表失败: {str(e)}")
            raise Exception(f"获取待审批面试列表失败: {str(e)}")
