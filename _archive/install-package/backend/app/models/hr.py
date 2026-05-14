import logging
from app.database import supabase
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)


class HR:
    def __init__(self, id: int, hr_name: str, feishu_user_id: str = None, created_at: str = None):
        self.id = id
        self.hr_name = hr_name
        self.feishu_user_id = feishu_user_id
        self.created_at = created_at

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "hr_name": self.hr_name,
            "feishu_user_id": self.feishu_user_id,
            "created_at": self.created_at
        }

    @staticmethod
    def get_all() -> List['HR']:
        try:
            response = supabase.table("hrs").select("*").order("created_at", desc=True).execute()
            return [HR(**item) for item in response.data]
        except Exception as e:
            logger.error(f"获取HR列表失败: {e}")
            return []

    @staticmethod
    def get_all_names() -> List[str]:
        try:
            response = supabase.table("hrs").select("hr_name").order("hr_name").execute()
            return [item["hr_name"] for item in response.data]
        except Exception as e:
            logger.error(f"获取HR姓名列表失败: {e}")
            return []

    @staticmethod
    def get_by_id(hr_id: int) -> Optional['HR']:
        try:
            response = supabase.table("hrs").select("*").eq("id", hr_id).execute()
            if response.data:
                return HR(**response.data[0])
            return None
        except Exception as e:
            logger.error(f"获取HR失败: {e}")
            return None

    @staticmethod
    def get_by_name(hr_name: str) -> Optional['HR']:
        try:
            response = supabase.table("hrs").select("*").eq("hr_name", hr_name).execute()
            if response.data:
                return HR(**response.data[0])
            return None
        except Exception as e:
            logger.error(f"获取HR失败: {e}")
            return None

    @staticmethod
    def create(hr_name: str, feishu_user_id: str = None) -> Optional['HR']:
        try:
            data = {
                "hr_name": hr_name
            }
            if feishu_user_id:
                data["feishu_user_id"] = feishu_user_id

            response = supabase.table("hrs").insert(data).execute()
            if response.data:
                logger.info(f"创建HR成功: {hr_name}")
                return HR(**response.data[0])
            return None
        except Exception as e:
            logger.error(f"创建HR失败: {e}")
            return None

    @staticmethod
    def update(hr_id: int, hr_name: str = None, feishu_user_id: str = None) -> Optional['HR']:
        try:
            data = {}
            if hr_name is not None:
                data["hr_name"] = hr_name
            if feishu_user_id is not None:
                data["feishu_user_id"] = feishu_user_id

            if not data:
                return HR.get_by_id(hr_id)

            response = supabase.table("hrs").update(data).eq("id", hr_id).execute()
            if response.data:
                logger.info(f"更新HR成功: id={hr_id}")
                return HR(**response.data[0])
            return None
        except Exception as e:
            logger.error(f"更新HR失败: {e}")
            return None

    @staticmethod
    def delete(hr_id: int) -> bool:
        try:
            response = supabase.table("hrs").delete().eq("id", hr_id).execute()
            logger.info(f"删除HR成功: id={hr_id}")
            return True
        except Exception as e:
            logger.error(f"删除HR失败: {e}")
            return False

    @staticmethod
    def get_feishu_user_id(hr_name: str) -> Optional[str]:
        hr = HR.get_by_name(hr_name)
        if hr and hr.feishu_user_id:
            return hr.feishu_user_id
        return None
