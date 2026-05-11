import logging
from app.database import supabase
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)

class JobInterviewer:
    def __init__(self, id: int, job_id: Optional[int], interviewer_name: str, interviewer_type: str = "初试面试官", is_default: bool = False, feishu_user_id: str = None, department: str = None, contact: str = None, created_at: str = None):
        self.id = id
        self.job_id = job_id
        self.interviewer_name = interviewer_name
        self.interviewer_type = interviewer_type
        self.is_default = is_default
        self.feishu_user_id = feishu_user_id
        self.department = department
        self.contact = contact
        self.created_at = created_at

    @staticmethod
    def get_by_job_id(job_id: int) -> List['JobInterviewer']:
        try:
            response = supabase.table("job_interviewers").select("*").eq("job_id", job_id).order("interviewer_type").order("interviewer_name").execute()
            result = []
            for row in response.data:
                result.append(JobInterviewer(
                    id=row["id"],
                    job_id=row.get("job_id"),
                    interviewer_name=row["interviewer_name"],
                    interviewer_type=row.get("interviewer_type", "初试面试官"),
                    is_default=row.get("is_default", False),
                    feishu_user_id=row.get("feishu_user_id"),
                    department=row.get("department"),
                    contact=row.get("contact"),
                    created_at=row.get("created_at")
                ))
            logger.info(f"获取岗位{job_id}的面试官列表成功，共{len(result)}条")
            return result
        except Exception as e:
            logger.error(f"获取岗位面试官列表失败: {str(e)}")
            raise Exception(f"获取岗位面试官列表失败: {str(e)}")

    @staticmethod
    def get_by_job_id_including_general(job_id: int) -> List['JobInterviewer']:
        try:
            response = supabase.table("job_interviewers").select("*").or_(
                f"job_id.eq.{job_id},job_id.is.null"
            ).order("job_id", desc=True).order("interviewer_type").order("interviewer_name").execute()
            result = []
            for row in response.data:
                result.append(JobInterviewer(
                    id=row["id"],
                    job_id=row.get("job_id"),
                    interviewer_name=row["interviewer_name"],
                    interviewer_type=row.get("interviewer_type", "初试面试官"),
                    is_default=row.get("is_default", False),
                    feishu_user_id=row.get("feishu_user_id"),
                    department=row.get("department"),
                    contact=row.get("contact"),
                    created_at=row.get("created_at")
                ))
            logger.info(f"获取岗位{job_id}的面试官列表（含通用）成功，共{len(result)}条")
            return result
        except Exception as e:
            logger.error(f"获取岗位面试官列表（含通用）失败: {str(e)}")
            raise Exception(f"获取岗位面试官列表（含通用）失败: {str(e)}")

    @staticmethod
    def get_by_job_id_and_type(job_id: int, interviewer_type: str) -> List['JobInterviewer']:
        try:
            response = supabase.table("job_interviewers").select("*").eq("job_id", job_id).eq("interviewer_type", interviewer_type).order("interviewer_name").execute()
            result = []
            for row in response.data:
                result.append(JobInterviewer(
                    id=row["id"],
                    job_id=row.get("job_id"),
                    interviewer_name=row["interviewer_name"],
                    interviewer_type=row.get("interviewer_type", "初试面试官"),
                    is_default=row.get("is_default", False),
                    feishu_user_id=row.get("feishu_user_id"),
                    created_at=row.get("created_at")
                ))
            logger.info(f"获取岗位{job_id}的{interviewer_type}列表成功，共{len(result)}条")
            return result
        except Exception as e:
            logger.error(f"获取岗位面试官列表失败: {str(e)}")
            raise Exception(f"获取岗位面试官列表失败: {str(e)}")

    @staticmethod
    def get_default_interviewer(job_id: int) -> Optional[str]:
        try:
            response = supabase.table("job_interviewers").select("interviewer_name").eq("job_id", job_id).eq("interviewer_type", "初试面试官").limit(1).execute()
            if response.data:
                return response.data[0]["interviewer_name"]
            response = supabase.table("job_interviewers").select("interviewer_name").eq("job_id", job_id).limit(1).execute()
            if response.data:
                return response.data[0]["interviewer_name"]
            return None
        except Exception as e:
            logger.error(f"获取默认面试官失败: {str(e)}")
            return None

    @staticmethod
    def create(job_id: Optional[int], interviewer_name: str, interviewer_type: str = "初试面试官", feishu_user_id: str = None, department: str = None, contact: str = None) -> 'JobInterviewer':
        try:
            data = {
                "job_id": job_id,
                "interviewer_name": interviewer_name,
                "interviewer_type": interviewer_type,
                "is_default": False,
                "feishu_user_id": feishu_user_id,
                "department": department,
                "contact": contact
            }
            response = supabase.table("job_interviewers").insert(data).execute()
            if response.data:
                row = response.data[0]
                logger.info(f"创建面试官成功，ID={row['id']}")
                return JobInterviewer(
                    id=row["id"],
                    job_id=row.get("job_id"),
                    interviewer_name=row["interviewer_name"],
                    interviewer_type=row.get("interviewer_type", "初试面试官"),
                    is_default=row.get("is_default", False),
                    feishu_user_id=row.get("feishu_user_id"),
                    department=row.get("department"),
                    contact=row.get("contact"),
                    created_at=row.get("created_at")
                )
            return None
        except Exception as e:
            logger.error(f"创建面试官失败: {str(e)}")
            raise Exception(f"创建面试官失败: {str(e)}")

    @staticmethod
    def create_batch(job_ids: Optional[List[int]], interviewer_name: str, interviewer_types: List[str], feishu_user_id: str = None, department: str = None, contact: str = None) -> List['JobInterviewer']:
        try:
            results = []
            if not job_ids or len(job_ids) == 0:
                for interviewer_type in interviewer_types:
                    existing = supabase.table("job_interviewers").select("id").is_("job_id", "null").eq("interviewer_name", interviewer_name).eq("interviewer_type", interviewer_type).execute()
                    if existing.data:
                        logger.warning(f"面试官{interviewer_name}已存在类型{interviewer_type}且无岗位关联，跳过")
                        continue
                    result = JobInterviewer.create(
                        job_id=None,
                        interviewer_name=interviewer_name,
                        interviewer_type=interviewer_type,
                        feishu_user_id=feishu_user_id,
                        department=department,
                        contact=contact
                    )
                    if result:
                        results.append(result)
            else:
                for job_id in job_ids:
                    for interviewer_type in interviewer_types:
                        existing = supabase.table("job_interviewers").select("id").eq("job_id", job_id).eq("interviewer_name", interviewer_name).eq("interviewer_type", interviewer_type).execute()
                        if existing.data:
                            logger.warning(f"面试官{interviewer_name}在岗位{job_id}已存在类型{interviewer_type}，跳过")
                            continue
                        result = JobInterviewer.create(
                            job_id=job_id,
                            interviewer_name=interviewer_name,
                            interviewer_type=interviewer_type,
                            feishu_user_id=feishu_user_id,
                            department=department,
                            contact=contact
                        )
                        if result:
                            results.append(result)
            logger.info(f"批量创建面试官成功，共{len(results)}条")
            return results
        except Exception as e:
            logger.error(f"批量创建面试官失败: {str(e)}")
            raise Exception(f"批量创建面试官失败: {str(e)}")

    @staticmethod
    def update(interviewer_id: int, job_id: Optional[int] = None, interviewer_name: str = None, interviewer_type: str = None, feishu_user_id: str = None, department: str = None, contact: str = None) -> 'JobInterviewer':
        try:
            update_data = {}
            if job_id is not None:
                update_data["job_id"] = job_id
            if interviewer_name is not None:
                update_data["interviewer_name"] = interviewer_name
            if interviewer_type is not None:
                update_data["interviewer_type"] = interviewer_type
            if feishu_user_id is not None:
                update_data["feishu_user_id"] = feishu_user_id
            if department is not None:
                update_data["department"] = department
            if contact is not None:
                update_data["contact"] = contact
            if not update_data:
                return JobInterviewer.get_by_id(interviewer_id)
            response = supabase.table("job_interviewers").update(update_data).eq("id", interviewer_id).execute()
            if response.data:
                row = response.data[0]
                logger.info(f"更新面试官成功，ID={interviewer_id}")
                return JobInterviewer(
                    id=row["id"],
                    job_id=row.get("job_id"),
                    interviewer_name=row["interviewer_name"],
                    interviewer_type=row.get("interviewer_type", "初试面试官"),
                    is_default=row.get("is_default", False),
                    feishu_user_id=row.get("feishu_user_id"),
                    department=row.get("department"),
                    contact=row.get("contact"),
                    created_at=row.get("created_at")
                )
            return None
        except Exception as e:
            logger.error(f"更新面试官失败: {str(e)}")
            raise Exception(f"更新面试官失败: {str(e)}")

    @staticmethod
    def batch_update_by_name(old_name: str, job_ids: Optional[List[int]], interviewer_types: List[str], feishu_user_id: str = None, department: str = None, contact: str = None) -> List['JobInterviewer']:
        try:
            supabase.table("job_interviewers").delete().eq("interviewer_name", old_name).execute()
            logger.info(f"已删除面试官{old_name}的所有旧记录")

            results = []
            if not job_ids or len(job_ids) == 0:
                for interviewer_type in interviewer_types:
                    result = JobInterviewer.create(
                        job_id=None,
                        interviewer_name=old_name,
                        interviewer_type=interviewer_type,
                        feishu_user_id=feishu_user_id,
                        department=department,
                        contact=contact
                    )
                    if result:
                        results.append(result)
            else:
                for job_id in job_ids:
                    for interviewer_type in interviewer_types:
                        result = JobInterviewer.create(
                            job_id=job_id,
                            interviewer_name=old_name,
                            interviewer_type=interviewer_type,
                            feishu_user_id=feishu_user_id,
                            department=department,
                            contact=contact
                        )
                        if result:
                            results.append(result)
            logger.info(f"批量更新面试官{old_name}成功，共{len(results)}条")
            return results
        except Exception as e:
            logger.error(f"批量更新面试官失败: {str(e)}")
            raise Exception(f"批量更新面试官失败: {str(e)}")

    @staticmethod
    def get_by_name(interviewer_name: str) -> List['JobInterviewer']:
        try:
            response = supabase.table("job_interviewers").select("*").eq("interviewer_name", interviewer_name).order("job_id", desc=True).order("interviewer_type").execute()
            result = []
            for row in response.data:
                result.append(JobInterviewer(
                    id=row["id"],
                    job_id=row.get("job_id"),
                    interviewer_name=row["interviewer_name"],
                    interviewer_type=row.get("interviewer_type", "初试面试官"),
                    is_default=row.get("is_default", False),
                    feishu_user_id=row.get("feishu_user_id"),
                    department=row.get("department"),
                    contact=row.get("contact"),
                    created_at=row.get("created_at")
                ))
            return result
        except Exception as e:
            logger.error(f"按姓名获取面试官失败: {str(e)}")
            return []

    @staticmethod
    def delete(interviewer_id: int) -> bool:
        try:
            response = supabase.table("job_interviewers").delete().eq("id", interviewer_id).execute()
            logger.info(f"删除面试官成功，ID={interviewer_id}")
            return len(response.data) > 0
        except Exception as e:
            logger.error(f"删除面试官失败: {str(e)}")
            raise Exception(f"删除面试官失败: {str(e)}")

    @staticmethod
    def get_by_id(interviewer_id: int) -> Optional['JobInterviewer']:
        try:
            response = supabase.table("job_interviewers").select("*").eq("id", interviewer_id).execute()
            if not response.data:
                return None
            row = response.data[0]
            return JobInterviewer(
                id=row["id"],
                job_id=row.get("job_id"),
                interviewer_name=row["interviewer_name"],
                interviewer_type=row.get("interviewer_type", "初试面试官"),
                is_default=row.get("is_default", False),
                feishu_user_id=row.get("feishu_user_id"),
                department=row.get("department"),
                contact=row.get("contact"),
                created_at=row.get("created_at")
            )
        except Exception as e:
            logger.error(f"获取面试官详情失败: {str(e)}")
            raise Exception(f"获取面试官详情失败: {str(e)}")

    @staticmethod
    def get_all_interviewers() -> List[str]:
        try:
            response = supabase.table("job_interviewers").select("interviewer_name").execute()
            names = list(set([row["interviewer_name"] for row in response.data]))
            names.sort()
            logger.info(f"获取所有面试官成功，共{len(names)}位")
            return names
        except Exception as e:
            logger.error(f"获取所有面试官失败: {str(e)}")
            return []

    @staticmethod
    def get_all() -> List['JobInterviewer']:
        try:
            response = supabase.table("job_interviewers").select("*, jobs(title)").order("job_id", desc=True).order("interviewer_type").order("interviewer_name").execute()
            result = []
            for row in response.data:
                result.append(JobInterviewer(
                    id=row["id"],
                    job_id=row.get("job_id"),
                    interviewer_name=row["interviewer_name"],
                    interviewer_type=row.get("interviewer_type", "初试面试官"),
                    is_default=row.get("is_default", False),
                    feishu_user_id=row.get("feishu_user_id"),
                    created_at=row.get("created_at")
                ))
            logger.info(f"获取所有面试官成功，共{len(result)}条")
            return result
        except Exception as e:
            logger.error(f"获取所有面试官失败: {str(e)}")
            raise Exception(f"获取所有面试官失败: {str(e)}")

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "job_id": self.job_id,
            "interviewer_name": self.interviewer_name,
            "interviewer_type": self.interviewer_type,
            "is_default": self.is_default,
            "feishu_user_id": self.feishu_user_id,
            "department": self.department,
            "contact": self.contact,
            "created_at": self.created_at
        }
