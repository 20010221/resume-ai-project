import logging
from app.database import supabase
from typing import List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class Announcement:
    def __init__(
        self,
        id: int,
        title: str,
        content: str = None,
        target_roles: list = None,
        publish_time: datetime = None,
        is_active: bool = True,
        created_by: str = None,
        created_at: datetime = None,
        updated_at: datetime = None
    ):
        self.id = id
        self.title = title
        self.content = content
        self.target_roles = target_roles or []
        self.publish_time = publish_time
        self.is_active = is_active
        self.created_by = created_by
        self.created_at = created_at
        self.updated_at = updated_at

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "content": self.content,
            "target_roles": self.target_roles,
            "publish_time": self.publish_time,
            "is_active": self.is_active,
            "created_by": self.created_by,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }

    @staticmethod
    def _row_to_announcement(row: dict) -> 'Announcement':
        return Announcement(
            id=row.get("id"),
            title=row.get("title"),
            content=row.get("content"),
            target_roles=row.get("target_roles") or [],
            publish_time=row.get("publish_time"),
            is_active=row.get("is_active", True),
            created_by=row.get("created_by"),
            created_at=row.get("created_at"),
            updated_at=row.get("updated_at")
        )

    @staticmethod
    def get_all() -> List['Announcement']:
        try:
            response = supabase.table("announcements").select("*").eq("is_active", True).order("publish_time", desc=True).execute()
            return [Announcement._row_to_announcement(item) for item in response.data]
        except Exception as e:
            logger.error(f"获取公告列表失败: {e}")
            return []

    @staticmethod
    def get_by_id(announcement_id: int) -> Optional['Announcement']:
        try:
            response = supabase.table("announcements").select("*").eq("id", announcement_id).execute()
            if response.data:
                return Announcement._row_to_announcement(response.data[0])
            return None
        except Exception as e:
            logger.error(f"获取公告失败: {e}")
            return None

    @staticmethod
    def create(data: dict) -> Optional['Announcement']:
        try:
            now = datetime.now().isoformat()
            insert_data = {
                "title": data.get("title"),
                "content": data.get("content"),
                "target_roles": data.get("target_roles", []),
                "publish_time": data.get("publish_time", now),
                "created_by": data.get("created_by"),
                "is_active": data.get("is_active", True)
            }
            response = supabase.table("announcements").insert(insert_data).execute()
            if response.data:
                logger.info(f"创建公告成功: {data.get('title')}")
                return Announcement._row_to_announcement(response.data[0])
            return None
        except Exception as e:
            logger.error(f"创建公告失败: {e}")
            return None

    @staticmethod
    def update(announcement_id: int, data: dict) -> Optional['Announcement']:
        try:
            update_data = {}
            if "title" in data:
                update_data["title"] = data["title"]
            if "content" in data:
                update_data["content"] = data["content"]
            if "target_roles" in data:
                update_data["target_roles"] = data["target_roles"]
            if "publish_time" in data:
                update_data["publish_time"] = data["publish_time"]
            if "is_active" in data:
                update_data["is_active"] = data["is_active"]

            if not update_data:
                return Announcement.get_by_id(announcement_id)

            update_data["updated_at"] = datetime.now().isoformat()

            response = supabase.table("announcements").update(update_data).eq("id", announcement_id).execute()
            if response.data:
                logger.info(f"更新公告成功: id={announcement_id}")
                return Announcement._row_to_announcement(response.data[0])
            return None
        except Exception as e:
            logger.error(f"更新公告失败: {e}")
            return None

    @staticmethod
    def delete(announcement_id: int) -> bool:
        try:
            result = Announcement.update(announcement_id, {"is_active": False})
            if result:
                logger.info(f"软删除公告成功: id={announcement_id}")
                return True
            return False
        except Exception as e:
            logger.error(f"软删除公告失败: {e}")
            return False

    @staticmethod
    def get_active_announcements() -> List['Announcement']:
        try:
            response = supabase.table("announcements").select("*").eq("is_active", True).order("publish_time", desc=True).execute()
            return [Announcement._row_to_announcement(item) for item in response.data]
        except Exception as e:
            logger.error(f"获取有效公告失败: {e}")
            return []

    @staticmethod
    def get_by_role(role: str) -> List['Announcement']:
        try:
            response = supabase.table("announcements").select("*").eq("is_active", True).order("publish_time", desc=True).execute()
            announcements = []
            for item in response.data:
                target_roles = item.get("target_roles") or []
                if not target_roles or len(target_roles) == 0 or role in target_roles:
                    announcements.append(Announcement._row_to_announcement(item))
            return announcements
        except Exception as e:
            logger.error(f"获取角色公告失败: {e}")
            return []

    @staticmethod
    def mark_as_read(announcement_id: int, user_id: str) -> bool:
        try:
            existing = supabase.table("announcement_reads").select("id").eq("announcement_id", announcement_id).eq("user_id", user_id).execute()
            if existing.data:
                return True
            supabase.table("announcement_reads").insert({
                "announcement_id": announcement_id,
                "user_id": user_id
            }).execute()
            logger.info(f"公告已读标记成功: announcement_id={announcement_id}, user_id={user_id}")
            return True
        except Exception as e:
            logger.error(f"标记公告已读失败: {e}")
            return False

    @staticmethod
    def get_unread_count(user_id: str, role: str) -> int:
        try:
            if role in ("boss", "admin"):
                announcements = Announcement.get_active_announcements()
            else:
                announcements = Announcement.get_by_role(role)
            if not announcements:
                return 0
            announcement_ids = [a.id for a in announcements]
            reads_response = supabase.table("announcement_reads").select("announcement_id").eq("user_id", user_id).execute()
            read_ids = set(r["announcement_id"] for r in reads_response.data)
            unread_count = sum(1 for aid in announcement_ids if aid not in read_ids)
            return unread_count
        except Exception as e:
            logger.error(f"获取未读公告数量失败: {e}")
            return 0

    @staticmethod
    def get_unread_announcements(user_id: str, role: str) -> List['Announcement']:
        try:
            if role in ("boss", "admin"):
                announcements = Announcement.get_active_announcements()
            else:
                announcements = Announcement.get_by_role(role)
            if not announcements:
                return []
            reads_response = supabase.table("announcement_reads").select("announcement_id").eq("user_id", user_id).execute()
            read_ids = set(r["announcement_id"] for r in reads_response.data)
            return [a for a in announcements if a.id not in read_ids]
        except Exception as e:
            logger.error(f"获取未读公告列表失败: {e}")
            return []

    @staticmethod
    def get_read_status_for_user(announcement_ids: List[int], user_id: str) -> dict:
        try:
            if not announcement_ids:
                return {}
            reads_response = supabase.table("announcement_reads").select("announcement_id, read_at").eq("user_id", user_id).in_("announcement_id", announcement_ids).execute()
            return {r["announcement_id"]: r["read_at"] for r in reads_response.data}
        except Exception as e:
            logger.error(f"获取公告已读状态失败: {e}")
            return {}
