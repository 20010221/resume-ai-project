import logging
from app.database import supabase
from app.schemas.interview import InterviewCreate, InterviewUpdate, InterviewResponse

logger = logging.getLogger(__name__)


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
        interview_round = None
        retest_status = None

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
            interview_round = interview.get("interview_round", "初试")
            retest_status = interview.get("retest_status")
            return InterviewResponse(
                id=interview.get("id"),
                candidate_id=interview.get("candidate_id"),
                interviewer=interview.get("interviewer"),
                interview_date=interview.get("interview_date"),
                interview_type=interview.get("interview_type"),
                feedback=interview.get("feedback"),
                result=interview.get("result"),
                rejection_reason=interview.get("rejection_reason"),
                rejection_details=interview.get("rejection_details"),
                onboarding_date=interview.get("onboarding_date"),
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
                interview_round=interview_round,
                retest_status=retest_status,
            )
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
            interview_round = interview["interview_round"] if "interview_round" in keys else "初试"
            retest_status = interview["retest_status"] if "retest_status" in keys else None
            return InterviewResponse(
                id=interview["id"],
                candidate_id=interview["candidate_id"],
                interviewer=interview["interviewer"],
                interview_date=interview["interview_date"] if "interview_date" in keys else None,
                interview_type=interview["interview_type"] if "interview_type" in keys else None,
                feedback=interview["feedback"] if "feedback" in keys else None,
                result=interview["result"] if "result" in keys else None,
                rejection_reason=interview["rejection_reason"] if "rejection_reason" in keys else None,
                rejection_details=interview["rejection_details"] if "rejection_details" in keys else None,
                onboarding_date=interview["onboarding_date"] if "onboarding_date" in keys else None,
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
                interview_round=interview_round,
                retest_status=retest_status,
            )

    @staticmethod
    def get_all():
        try:
            response = supabase.table("interviews").select("*").order("interview_date", desc=True).execute()
            logger.info(f"从Supabase获取面试列表成功，共{len(response.data)}条")
            return [Interview._row_to_response(i) for i in response.data]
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
            data = {
            "candidate_id": interview.candidate_id,
            "hr_name": interview.hr_name,
            "interviewer": interview.interviewer,
            "interview_date": interview.interview_date,
            "interview_type": interview.interview_type,
            "feedback": interview.feedback,
            "result": interview.result,
            "rejection_reason": interview.rejection_reason,
            "rejection_details": interview.rejection_details,
            "onboarding_date": interview.onboarding_date,
            "interview_round": interview.interview_round or "初试",
            "retest_status": interview.retest_status,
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
            field_map = {
                "interviewer": interview.interviewer,
                "interview_date": interview.interview_date,
                "interview_type": interview.interview_type,
                "feedback": interview.feedback,
                "result": interview.result,
                "rejection_reason": interview.rejection_reason,
                "rejection_details": interview.rejection_details,
                "onboarding_date": interview.onboarding_date,
                "interview_round": interview.interview_round,
                "retest_status": interview.retest_status,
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
