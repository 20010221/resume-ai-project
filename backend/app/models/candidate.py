import logging
from datetime import datetime
from app.database import supabase
from app.schemas.candidate import CandidateCreate, CandidateUpdate, CandidateResponse

logger = logging.getLogger(__name__)

class Candidate:
    @staticmethod
    def get_all(page: int = None, page_size: int = None, hr_name: str = None):
        try:
            query = supabase.table("candidates").select("*", count="exact").order("created_at", desc=True)
            if hr_name:
                query = query.eq("hr_name", hr_name)
            if page is not None and page_size is not None:
                start = (page - 1) * page_size
                end = start + page_size - 1
                query = query.range(start, end)
            response = query.execute()
            total = response.count if hasattr(response, 'count') and response.count is not None else len(response.data)
            logger.info(f"从Supabase获取候选人列表成功，共{total}条，当前页{page}条数{len(response.data)}")
            return {
                "items": [Candidate._row_to_response(c) for c in response.data],
                "total": total,
                "page": page,
                "page_size": page_size
            }
        except Exception as e:
            logger.error(f"从Supabase获取候选人列表失败: {str(e)}")
            raise Exception(f"获取候选人列表失败: {str(e)}")

    @staticmethod
    def get_filtered(job_id=None, status=None, name=None, date_from=None, date_to=None, score_min=None, score_max=None, page: int = None, page_size: int = None, hr_name: str = None):
        try:
            query = supabase.table("candidates").select("*", count="exact")
            if job_id:
                query = query.eq("job_id", job_id)
            if status:
                query = query.eq("status", status)
            if name:
                query = query.ilike("name", f"%{name}%")
            if date_from:
                query = query.gte("created_at", date_from)
            if date_to:
                query = query.lte("created_at", date_to)
            if score_min is not None:
                query = query.gte("score", score_min)
            if score_max is not None:
                query = query.lte("score", score_max)
            if hr_name:
                query = query.eq("hr_name", hr_name)
            if page is not None and page_size is not None:
                start = (page - 1) * page_size
                end = start + page_size - 1
                query = query.range(start, end)
            response = query.order("created_at", desc=True).execute()
            total = response.count if hasattr(response, 'count') and response.count is not None else len(response.data)
            logger.info(f"从Supabase筛选候选人列表成功，共{total}条，当前页{page}条数{len(response.data)}")
            return {
                "items": [Candidate._row_to_response(c) for c in response.data],
                "total": total,
                "page": page,
                "page_size": page_size
            }
        except Exception as e:
            logger.error(f"从Supabase筛选候选人列表失败: {str(e)}")
            raise Exception(f"筛选候选人列表失败: {str(e)}")

    @staticmethod
    def get_by_id(candidate_id):
        try:
            response = supabase.table("candidates").select("*").eq("id", candidate_id).execute()
            if not response.data:
                return None
            logger.info(f"从Supabase获取候选人ID={candidate_id}成功")
            return Candidate._row_to_response(response.data[0])
        except Exception as e:
            logger.error(f"从Supabase获取候选人ID={candidate_id}失败: {str(e)}")
            raise Exception(f"获取候选人详情失败: {str(e)}")

    @staticmethod
    def get_by_email(email: str):
        try:
            response = supabase.table("candidates").select("*").eq("email", email).execute()
            if not response.data:
                return None
            logger.info(f"从Supabase获取候选人email={email}成功")
            return Candidate._row_to_response(response.data[0])
        except Exception as e:
            logger.error(f"从Supabase获取候选人email={email}失败: {str(e)}")
            return None

    @staticmethod
    def get_by_job_ids(job_ids: list, page: int = None, page_size: int = None):
        try:
            if not job_ids:
                return {
                    "items": [],
                    "total": 0,
                    "page": page,
                    "page_size": page_size
                }
            query = supabase.table("candidates").select("*", count="exact").in_("job_id", job_ids).order("created_at", desc=True)
            if page is not None and page_size is not None:
                start = (page - 1) * page_size
                end = start + page_size - 1
                query = query.range(start, end)
            response = query.execute()
            total = response.count if hasattr(response, 'count') and response.count is not None else len(response.data)
            logger.info(f"从Supabase按岗位ID列表获取候选人成功，共{total}条")
            return {
                "items": [Candidate._row_to_response(c) for c in response.data],
                "total": total,
                "page": page,
                "page_size": page_size
            }
        except Exception as e:
            logger.error(f"从Supabase按岗位ID列表获取候选人失败: {str(e)}")
            raise Exception(f"按岗位ID列表获取候选人失败: {str(e)}")

    @staticmethod
    def _row_to_response(candidate):
        if isinstance(candidate, dict):
            return CandidateResponse(
                id=candidate.get("id"),
                name=candidate.get("name"),
                email=candidate.get("email"),
                phone=candidate.get("phone"),
                job_category=candidate.get("job_category"),
                job_id=candidate.get("job_id"),
                resume_path=candidate.get("resume_path"),
                status=candidate.get("status"),
                read_status=candidate.get("read_status", "未读"),
                score=candidate.get("score"),
                education=candidate.get("education"),
                major=candidate.get("major"),
                work_years=candidate.get("work_years"),
                skills=candidate.get("skills"),
                score_reason=candidate.get("score_reason"),
                score_highlights=candidate.get("score_highlights"),
                score_concerns=candidate.get("score_concerns"),
                recommendation=candidate.get("recommendation"),
                processing_status=candidate.get("processing_status", "pending"),
                attachments=candidate.get("attachments"),
                hr_name=candidate.get("hr_name"),
                created_at=candidate.get("created_at")
            )
        else:
            keys = candidate.keys() if hasattr(candidate, 'keys') else []
            return CandidateResponse(
                id=candidate["id"],
                name=candidate["name"],
                email=candidate["email"],
                phone=candidate["phone"] if "phone" in keys else None,
                job_category=candidate["job_category"] if "job_category" in keys else None,
                job_id=candidate["job_id"] if "job_id" in keys else None,
                resume_path=candidate["resume_path"] if "resume_path" in keys else None,
                status=candidate["status"],
                read_status=candidate["read_status"] if "read_status" in keys else "未读",
                score=candidate["score"] if "score" in keys else None,
                education=candidate["education"] if "education" in keys else None,
                major=candidate["major"] if "major" in keys else None,
                work_years=candidate["work_years"] if "work_years" in keys else None,
                skills=candidate["skills"] if "skills" in keys else None,
                score_reason=candidate["score_reason"] if "score_reason" in keys else None,
                score_highlights=candidate["score_highlights"] if "score_highlights" in keys else None,
                score_concerns=candidate["score_concerns"] if "score_concerns" in keys else None,
                recommendation=candidate["recommendation"] if "recommendation" in keys else None,
                processing_status=candidate["processing_status"] if "processing_status" in keys else "pending",
                attachments=candidate["attachments"] if "attachments" in keys else None,
                hr_name=candidate["hr_name"] if "hr_name" in keys else None,
                created_at=candidate["created_at"]
            )

    @staticmethod
    def create(candidate: CandidateCreate):
        try:
            data = {
                "name": candidate.name,
                "email": candidate.email,
                "phone": candidate.phone,
                "job_category": candidate.job_category,
                "job_id": candidate.job_id,
                "resume_path": candidate.resume_path,
                "status": candidate.status or "待筛选",
                "read_status": candidate.read_status or "未读",
                "education": candidate.education,
                "major": candidate.major,
                "work_years": candidate.work_years,
                "skills": candidate.skills,
                "processing_status": candidate.processing_status or "pending",
                "hr_name": candidate.hr_name
            }
            response = supabase.table("candidates").insert(data).execute()
            if response.data:
                logger.info(f"在Supabase创建候选人成功，ID={response.data[0]['id']}")
                return Candidate._row_to_response(response.data[0])
            return None
        except Exception as e:
            logger.error(f"在Supabase创建候选人失败: {str(e)}")
            raise Exception(f"创建候选人失败: {str(e)}")

    @staticmethod
    def update(candidate_id, candidate: CandidateUpdate):
        try:
            update_data = {}
            field_map = {
                "name": candidate.name,
                "email": candidate.email,
                "phone": candidate.phone,
                "job_category": candidate.job_category,
                "job_id": candidate.job_id,
                "status": candidate.status,
                "read_status": candidate.read_status,
                "score": candidate.score,
                "resume_path": candidate.resume_path,
                "education": candidate.education,
                "major": candidate.major,
                "work_years": candidate.work_years,
                "skills": candidate.skills,
                "score_reason": candidate.score_reason,
                "score_highlights": candidate.score_highlights,
                "score_concerns": candidate.score_concerns,
                "recommendation": candidate.recommendation,
                "processing_status": candidate.processing_status,
                "hr_name": candidate.hr_name,
            }

            for field, value in field_map.items():
                if value is not None:
                    update_data[field] = value

            try:
                update_data["status_changed_at"] = datetime.now().isoformat()
            except:
                pass

            if not update_data:
                return Candidate.get_by_id(candidate_id)

            response = supabase.table("candidates").update(update_data).eq("id", candidate_id).execute()
            if response.data:
                logger.info(f"在Supabase更新候选人成功，ID={candidate_id}")
                return Candidate._row_to_response(response.data[0])
            return Candidate.get_by_id(candidate_id)
        except Exception as e:
            logger.error(f"在Supabase更新候选人失败: {str(e)}")
            raise Exception(f"更新候选人失败: {str(e)}")

    @staticmethod
    def update_status(candidate_id, status):
        try:
            supabase.table("candidates").update({"status": status}).eq("id", candidate_id).execute()
            logger.info(f"在Supabase更新候选人状态成功，ID={candidate_id}")
        except Exception as e:
            logger.error(f"在Supabase更新候选人状态失败: {str(e)}")
            raise Exception(f"更新候选人状态失败: {str(e)}")

    @staticmethod
    def update_resume_path(candidate_id, resume_path):
        try:
            supabase.table("candidates").update({"resume_path": resume_path}).eq("id", candidate_id).execute()
            logger.info(f"在Supabase更新简历路径成功，ID={candidate_id}")
        except Exception as e:
            logger.error(f"在Supabase更新简历路径失败: {str(e)}")
            raise Exception(f"更新简历路径失败: {str(e)}")

    @staticmethod
    def delete(candidate_id):
        try:
            supabase.table("interviews").delete().eq("candidate_id", candidate_id).execute()
            response = supabase.table("candidates").delete().eq("id", candidate_id).execute()
            logger.info(f"在Supabase删除候选人成功，ID={candidate_id}")
            return len(response.data) > 0
        except Exception as e:
            logger.error(f"在Supabase删除候选人失败: {str(e)}")
            raise Exception(f"删除候选人失败: {str(e)}")

    @staticmethod
    def get_stats():
        try:
            status_response = supabase.table("candidates").select("status").execute()
            status_counts = {}
            for row in status_response.data:
                status = row.get("status")
                status_counts[status] = status_counts.get(status, 0) + 1

            total = sum(status_counts.values())

            recent_response = supabase.table("candidates").select("id, name, status, score, created_at").order("created_at", desc=True).limit(5).execute()
            recent = recent_response.data

            logger.info(f"从Supabase获取统计数据成功，共{total}条候选人")

            return {
                "total": total,
                "pending": status_counts.get("待筛选", 0),
                "passed_initial": status_counts.get("通过初筛", 0),
                "interview_scheduled": status_counts.get("已安排面试", 0),
                "interviewing": status_counts.get("面试中", 0),
                "interviewed": status_counts.get("已面试", 0),
                "pending_hr_approval": status_counts.get("待HR审批", 0),
                "pending_director_approval": status_counts.get("待总监审批", 0),
                "pending_boss_approval": status_counts.get("待老板审批", 0),
                "passed_interview": status_counts.get("面试通过", 0),
                "failed_interview": status_counts.get("面试未通过", 0),
                "rejected": status_counts.get("待淘汰", 0),
                "recent_candidates": recent
            }
        except Exception as e:
            logger.error(f"从Supabase获取统计数据失败: {str(e)}")
            raise Exception(f"获取统计数据失败: {str(e)}")