import logging
from datetime import datetime
from app.database import supabase
from app.schemas.talent_pool import TalentPoolCreate, TalentPoolUpdate, TalentPoolResponse

logger = logging.getLogger(__name__)

class TalentPool:
    @staticmethod
    def get_all():
        try:
            response = supabase.table("talent_pool").select("*").order("created_at", desc=True).execute()
            logger.info(f"从Supabase获取人才库列表成功，共{len(response.data)}条")
            return [TalentPool._row_to_response(t) for t in response.data]
        except Exception as e:
            logger.error(f"从Supabase获取人才库列表失败: {str(e)}")
            raise Exception(f"获取人才库列表失败: {str(e)}")

    @staticmethod
    def get_filtered(category=None, status=None, job_id=None, skills=None, score_min=None, score_max=None, name=None):
        try:
            query = supabase.table("talent_pool").select("*")
            if category:
                query = query.eq("category", category)
            if status:
                query = query.eq("status", status)
            else:
                query = query.eq("status", "active")
            if skills:
                query = query.ilike("skills", f"%{skills}%")
            if score_min is not None:
                query = query.gte("score", score_min)
            if score_max is not None:
                query = query.lte("score", score_max)
            if name:
                query = query.ilike("name", f"%{name}%")
            response = query.order("created_at", desc=True).execute()
            results = [TalentPool._row_to_response(t) for t in response.data]
            if job_id:
                results = [r for r in results if r.job_id == job_id]
            logger.info(f"从Supabase筛选人才库列表成功，共{len(results)}条")
            return results
        except Exception as e:
            logger.error(f"从Supabase筛选人才库列表失败: {str(e)}")
            raise Exception(f"筛选人才库列表失败: {str(e)}")

    @staticmethod
    def get_by_id(talent_id):
        try:
            response = supabase.table("talent_pool").select("*").eq("id", talent_id).execute()
            if not response.data:
                return None
            logger.info(f"从Supabase获取人才库ID={talent_id}成功")
            return TalentPool._row_to_response(response.data[0])
        except Exception as e:
            logger.error(f"从Supabase获取人才库ID={talent_id}失败: {str(e)}")
            raise Exception(f"获取人才库详情失败: {str(e)}")

    @staticmethod
    def _row_to_response(row):
        return TalentPoolResponse(
            id=row.get("id"),
            name=row.get("name"),
            email=row.get("email"),
            phone=row.get("phone"),
            category=row.get("category", "hiring_reserve"),
            status=row.get("status", "active"),
            job_id=row.get("job_id"),
            skills=row.get("skills"),
            score=row.get("score"),
            source_candidate_id=row.get("source_candidate_id"),
            notes=row.get("notes"),
            blacklist_reason=row.get("blacklist_reason"),
            interview_feedback=row.get("interview_feedback"),
            hr_approval_comment=row.get("hr_approval_comment"),
            interviewer_approval_comment=row.get("interviewer_approval_comment"),
            boss_approval_comment=row.get("boss_approval_comment"),
            hired_at=row.get("hired_at"),
            created_at=row.get("created_at"),
            updated_at=row.get("updated_at")
        )

    @staticmethod
    def create(talent: TalentPoolCreate):
        try:
            data = {
                "name": talent.name,
                "email": talent.email,
                "phone": talent.phone,
                "category": talent.category or "hiring_reserve",
                "status": talent.status or "active",
                "job_id": talent.job_id,
                "skills": talent.skills,
                "score": talent.score,
                "source_candidate_id": talent.source_candidate_id,
                "notes": talent.notes,
                "blacklist_reason": talent.blacklist_reason,
                "interview_feedback": talent.interview_feedback,
                "hr_approval_comment": talent.hr_approval_comment,
                "interviewer_approval_comment": talent.interviewer_approval_comment,
                "boss_approval_comment": talent.boss_approval_comment,
                "hired_at": talent.hired_at.isoformat() if talent.hired_at else None
            }
            response = supabase.table("talent_pool").insert(data).execute()
            if response.data:
                logger.info(f"在Supabase创建人才库记录成功，ID={response.data[0]['id']}")
                return TalentPool._row_to_response(response.data[0])
            return None
        except Exception as e:
            logger.error(f"在Supabase创建人才库记录失败: {str(e)}")
            raise Exception(f"创建人才库记录失败: {str(e)}")

    @staticmethod
    def update(talent_id, talent: TalentPoolUpdate):
        try:
            update_data = {}
            field_map = {
                "name": talent.name,
                "email": talent.email,
                "phone": talent.phone,
                "category": talent.category,
                "status": talent.status,
                "job_id": talent.job_id,
                "skills": talent.skills,
                "score": talent.score,
                "notes": talent.notes,
                "blacklist_reason": talent.blacklist_reason,
                "hired_at": talent.hired_at.isoformat() if talent.hired_at else None,
            }
            for field, value in field_map.items():
                if value is not None:
                    update_data[field] = value
            if not update_data:
                return TalentPool.get_by_id(talent_id)
            response = supabase.table("talent_pool").update(update_data).eq("id", talent_id).execute()
            if response.data:
                logger.info(f"在Supabase更新人才库记录成功，ID={talent_id}")
                return TalentPool._row_to_response(response.data[0])
            return TalentPool.get_by_id(talent_id)
        except Exception as e:
            logger.error(f"在Supabase更新人才库记录失败: {str(e)}")
            raise Exception(f"更新人才库记录失败: {str(e)}")

    @staticmethod
    def delete(talent_id):
        try:
            response = supabase.table("talent_pool").delete().eq("id", talent_id).execute()
            logger.info(f"在Supabase删除人才库记录成功，ID={talent_id}")
            return len(response.data) > 0
        except Exception as e:
            logger.error(f"在Supabase删除人才库记录失败: {str(e)}")
            raise Exception(f"删除人才库记录失败: {str(e)}")

    @staticmethod
    def get_stats():
        try:
            response = supabase.table("talent_pool").select("category, status").execute()
            hiring_reserve_count = 0
            outsource_count = 0
            blacklisted_count = 0
            for row in response.data:
                if row.get("status") == "blacklisted":
                    blacklisted_count += 1
                elif row.get("category") == "hiring_reserve":
                    hiring_reserve_count += 1
                elif row.get("category") == "outsource":
                    outsource_count += 1
            total = len(response.data)
            logger.info(f"从Supabase获取人才库统计数据成功，共{total}条")
            return {
                "total": total,
                "hiring_reserve": hiring_reserve_count,
                "outsource": outsource_count,
                "blacklisted": blacklisted_count
            }
        except Exception as e:
            logger.error(f"从Supabase获取人才库统计数据失败: {str(e)}")
            return {
                "total": 0,
                "hiring_reserve": 0,
                "outsource": 0,
                "blacklisted": 0
            }
