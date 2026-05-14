import logging
from app.database import supabase
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)

class JobInterviewer:
    def __init__(self, id: int, job_id: int, interviewer_name: str, is_default: bool = False, feishu_user_id: str = None, created_at: str = None):
        self.id = id
        self.job_id = job_id
        self.interviewer_name = interviewer_name
        self.is_default = is_default
        self.feishu_user_id = feishu_user_id
        self.created_at = created_at

    @staticmethod
    def get_by_job_id(job_id: int) -> List['JobInterviewer']:
        try:
            response = supabase.table("job_interviewers").select("*").eq("job_id", job_id).order("is_default", desc=True).execute()
            result = []
            for row in response.data:
                result.append(JobInterviewer(
                    id=row["id"],
                    job_id=row["job_id"],
                    interviewer_name=row["interviewer_name"],
                    is_default=row.get("is_default", False),
                    feishu_user_id=row.get("feishu_user_id"),
                    created_at=row.get("created_at")
                ))
            logger.info(f"获取岗位{job_id}的面试官列表成功，共{len(result)}条")
            return result
        except Exception as e:
            logger.error(f"获取岗位面试官列表失败: {str(e)}")
            raise Exception(f"获取岗位面试官列表失败: {str(e)}")

    @staticmethod
    def get_by_job_id_including_general(job_id: int) -> List['JobInterviewer']:
        """获取指定岗位的面试官，同时包含通用面试官（job_id为null）"""
        try:
            response = supabase.table("job_interviewers").select("*").or_(
                f"job_id.eq.{job_id},job_id.is.null"
            ).order("is_default", desc=True).execute()
            
            result = []
            for row in response.data:
                result.append(JobInterviewer(
                    id=row["id"],
                    job_id=row.get("job_id"),
                    interviewer_name=row["interviewer_name"],
                    is_default=row.get("is_default", False),
                    feishu_user_id=row.get("feishu_user_id"),
                    created_at=row.get("created_at")
                ))
            logger.info(f"获取岗位{job_id}的面试官列表（含通用）成功，共{len(result)}条")
            return result
        except Exception as e:
            logger.error(f"获取岗位面试官列表失败: {str(e)}")
            raise Exception(f"获取岗位面试官列表失败: {str(e)}")

    @staticmethod
    def get_default_interviewer(job_id: int) -> Optional[str]:
        try:
            response = supabase.table("job_interviewers").select("interviewer_name").eq("job_id", job_id).eq("is_default", True).execute()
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
    def create(job_id: int, interviewer_name: str, is_default: bool = False, feishu_user_id: str = None) -> 'JobInterviewer':
        try:
            if is_default:
                supabase.table("job_interviewers").update({"is_default": False}).eq("job_id", job_id).execute()
            data = {
                "job_id": job_id,
                "interviewer_name": interviewer_name,
                "is_default": is_default,
                "feishu_user_id": feishu_user_id
            }
            response = supabase.table("job_interviewers").insert(data).execute()
            if response.data:
                row = response.data[0]
                logger.info(f"创建面试官成功，ID={row['id']}")
                return JobInterviewer(
                    id=row["id"],
                    job_id=row["job_id"],
                    interviewer_name=row["interviewer_name"],
                    is_default=row.get("is_default", False),
                    feishu_user_id=row.get("feishu_user_id"),
                    created_at=row.get("created_at")
                )
            return None
        except Exception as e:
            logger.error(f"创建面试官失败: {str(e)}")
            raise Exception(f"创建面试官失败: {str(e)}")

    @staticmethod
    def update(interviewer_id: int, interviewer_name: str = None, is_default: bool = None, feishu_user_id: str = None) -> 'JobInterviewer':
        try:
            update_data = {}
            if interviewer_name is not None:
                update_data["interviewer_name"] = interviewer_name
            if is_default is not None:
                update_data["is_default"] = is_default
            if feishu_user_id is not None:
                update_data["feishu_user_id"] = feishu_user_id
            if not update_data:
                return JobInterviewer.get_by_id(interviewer_id)
            if is_default:
                existing = supabase.table("job_interviewers").select("job_id").eq("id", interviewer_id).execute()
                if existing.data:
                    job_id = existing.data[0]["job_id"]
                    supabase.table("job_interviewers").update({"is_default": False}).eq("job_id", job_id).execute()
            response = supabase.table("job_interviewers").update(update_data).eq("id", interviewer_id).execute()
            if response.data:
                row = response.data[0]
                logger.info(f"更新面试官成功，ID={interviewer_id}")
                return JobInterviewer(
                    id=row["id"],
                    job_id=row["job_id"],
                    interviewer_name=row["interviewer_name"],
                    is_default=row.get("is_default", False),
                    feishu_user_id=row.get("feishu_user_id"),
                    created_at=row.get("created_at")
                )
            return None
        except Exception as e:
            logger.error(f"更新面试官失败: {str(e)}")
            raise Exception(f"更新面试官失败: {str(e)}")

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
                job_id=row["job_id"],
                interviewer_name=row["interviewer_name"],
                is_default=row.get("is_default", False),
                feishu_user_id=row.get("feishu_user_id"),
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
            response = supabase.table("job_interviewers").select("*, jobs(title)").order("job_id").order("is_default", desc=True).execute()
            result = []
            for row in response.data:
                result.append(JobInterviewer(
                    id=row["id"],
                    job_id=row["job_id"],
                    interviewer_name=row["interviewer_name"],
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
            "is_default": self.is_default,
            "feishu_user_id": self.feishu_user_id,
            "created_at": self.created_at
        }
