import logging
from app.database import supabase
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)


class HRInterviewer:
    def __init__(self, id: int, name: str, department: str = None, contact: str = None,
                 feishu_user_id: str = None, is_active: bool = True,
                 created_at: str = None, updated_at: str = None):
        self.id = id
        self.name = name
        self.department = department
        self.contact = contact
        self.feishu_user_id = feishu_user_id
        self.is_active = is_active
        self.created_at = created_at
        self.updated_at = updated_at

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "department": self.department,
            "contact": self.contact,
            "feishu_user_id": self.feishu_user_id,
            "is_active": self.is_active,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }

    @staticmethod
    def get_all() -> List['HRInterviewer']:
        try:
            response = supabase.table("hr_interviewers").select("*").order("created_at", desc=True).execute()
            return [HRInterviewer(**item) for item in response.data]
        except Exception as e:
            logger.error(f"获取面试官列表失败: {e}")
            return []

    @staticmethod
    def get_by_id(interviewer_id: int) -> Optional['HRInterviewer']:
        try:
            response = supabase.table("hr_interviewers").select("*").eq("id", interviewer_id).execute()
            if response.data:
                return HRInterviewer(**response.data[0])
            return None
        except Exception as e:
            logger.error(f"获取面试官失败: {e}")
            return None

    @staticmethod
    def get_by_name(name: str) -> Optional['HRInterviewer']:
        try:
            response = supabase.table("hr_interviewers").select("*").eq("name", name).execute()
            if response.data:
                return HRInterviewer(**response.data[0])
            return None
        except Exception as e:
            logger.error(f"获取面试官失败: {e}")
            return None

    @staticmethod
    def get_active_interviewers() -> List['HRInterviewer']:
        try:
            response = supabase.table("hr_interviewers").select("*").eq("is_active", True).order("name").execute()
            return [HRInterviewer(**item) for item in response.data]
        except Exception as e:
            logger.error(f"获取在职面试官列表失败: {e}")
            return []

    @staticmethod
    def create(name: str, department: str = None, contact: str = None,
               feishu_user_id: str = None) -> Optional['HRInterviewer']:
        try:
            data = {
                "name": name
            }
            if department is not None:
                data["department"] = department
            if contact is not None:
                data["contact"] = contact
            if feishu_user_id is not None:
                data["feishu_user_id"] = feishu_user_id

            logger.info(f"尝试创建面试官: name={name}, data={data}")

            response = supabase.table("hr_interviewers").insert(data).execute()

            logger.info(f"Supabase响应: data={response.data}, status_code={getattr(response, 'status_code', 'N/A')}")

            if response.data:
                logger.info(f"创建面试官成功: {name}")
                return HRInterviewer(**response.data[0])
            else:
                logger.error(f"创建面试官失败: response.data为空, response={response}")
                return None
        except Exception as e:
            import traceback
            logger.error(f"创建面试官异常: type={type(e).__name__}, message={str(e)}")
            logger.error(traceback.format_exc())
            return None

    @staticmethod
    def update(interviewer_id: int, name: str = None, department: str = None,
               contact: str = None, feishu_user_id: str = None,
               is_active: bool = None) -> Optional['HRInterviewer']:
        try:
            data = {}
            if name is not None:
                data["name"] = name
            if department is not None:
                data["department"] = department
            if contact is not None:
                data["contact"] = contact
            if feishu_user_id is not None:
                data["feishu_user_id"] = feishu_user_id
            if is_active is not None:
                data["is_active"] = is_active

            if not data:
                return HRInterviewer.get_by_id(interviewer_id)

            from datetime import datetime
            data["updated_at"] = datetime.now().isoformat()

            response = supabase.table("hr_interviewers").update(data).eq("id", interviewer_id).execute()
            if response.data:
                logger.info(f"更新面试官成功: id={interviewer_id}")
                return HRInterviewer(**response.data[0])
            return None
        except Exception as e:
            logger.error(f"更新面试官失败: {e}")
            return None

    @staticmethod
    def delete(interviewer_id: int) -> bool:
        return HRInterviewer.update(interviewer_id, is_active=False) is not None

    @staticmethod
    def get_feishu_user_id(name: str) -> Optional[str]:
        interviewer = HRInterviewer.get_by_name(name)
        if interviewer and interviewer.feishu_user_id:
            return interviewer.feishu_user_id
        return None
