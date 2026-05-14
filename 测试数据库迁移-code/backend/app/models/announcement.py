import logging
from sqlalchemy import select, update as sa_update, delete as sa_delete, func, desc
from app.database import AsyncSessionLocal, Base
from typing import List, Optional
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, JSON

logger = logging.getLogger(__name__)

class AnnouncementModel(Base):
    __tablename__ = "announcements"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    content = Column(Text, nullable=True)
    target_roles = Column(JSON, default=list)
    publish_time = Column(DateTime(timezone=True), nullable=True)
    is_active = Column(Boolean, default=True)
    created_by = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=True)

class AnnouncementReadModel(Base):
    __tablename__ = "announcement_reads"

    id = Column(Integer, primary_key=True, index=True)
    announcement_id = Column(Integer, nullable=False, index=True)
    user_id = Column(String, nullable=False, index=True)
    read_at = Column(DateTime(timezone=True), server_default=func.now())

class Announcement:
    def __init__(self, id: int, title: str, content: str = None, target_roles: list = None,
                 publish_time: datetime = None, is_active: bool = True, created_by: str = None,
                 created_at: datetime = None, updated_at: datetime = None):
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
            "publish_time": self.publish_time.isoformat() if isinstance(self.publish_time, datetime) else self.publish_time,
            "is_active": self.is_active,
            "created_by": self.created_by,
            "created_at": self.created_at.isoformat() if isinstance(self.created_at, datetime) else self.created_at,
            "updated_at": self.updated_at.isoformat() if isinstance(self.updated_at, datetime) else self.updated_at
        }

    @staticmethod
    def _orm_to_obj(orm_obj) -> 'Announcement':
        return Announcement(
            id=orm_obj.id,
            title=orm_obj.title,
            content=orm_obj.content,
            target_roles=orm_obj.target_roles or [],
            publish_time=orm_obj.publish_time,
            is_active=orm_obj.is_active if orm_obj.is_active is not None else True,
            created_by=orm_obj.created_by,
            created_at=orm_obj.created_at,
            updated_at=orm_obj.updated_at
        )

    @staticmethod
    async def get_all() -> List['Announcement']:
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(AnnouncementModel).where(AnnouncementModel.is_active == True)
                    .order_by(desc(AnnouncementModel.publish_time))
                )
                return [Announcement._orm_to_obj(r) for r in result.scalars().all()]
        except Exception as e:
            logger.error(f"获取公告列表失败: {e}")
            return []

    @staticmethod
    async def get_by_id(announcement_id: int) -> Optional['Announcement']:
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(AnnouncementModel).where(AnnouncementModel.id == announcement_id)
                )
                r = result.scalars().first()
                if r:
                    return Announcement._orm_to_obj(r)
                return None
        except Exception as e:
            logger.error(f"获取公告失败: {e}")
            return None

    @staticmethod
    async def create(data: dict) -> Optional['Announcement']:
        try:
            async with AsyncSessionLocal() as session:
                now = datetime.now()
                orm_obj = AnnouncementModel(
                    title=data.get("title"),
                    content=data.get("content"),
                    target_roles=data.get("target_roles", []),
                    publish_time=data.get("publish_time", now),
                    created_by=data.get("created_by"),
                    is_active=data.get("is_active", True)
                )
                session.add(orm_obj)
                await session.commit()
                await session.refresh(orm_obj)
                logger.info(f"创建公告成功: {data.get('title')}")
                return Announcement._orm_to_obj(orm_obj)
        except Exception as e:
            logger.error(f"创建公告失败: {e}")
            return None

    @staticmethod
    async def update(announcement_id: int, data: dict) -> Optional['Announcement']:
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(AnnouncementModel).where(AnnouncementModel.id == announcement_id)
                )
                orm_obj = result.scalars().first()
                if not orm_obj:
                    return None
                if "title" in data: orm_obj.title = data["title"]
                if "content" in data: orm_obj.content = data["content"]
                if "target_roles" in data: orm_obj.target_roles = data["target_roles"]
                if "publish_time" in data: orm_obj.publish_time = data["publish_time"]
                if "is_active" in data: orm_obj.is_active = data["is_active"]
                orm_obj.updated_at = datetime.now()
                await session.commit()
                await session.refresh(orm_obj)
                logger.info(f"更新公告成功: id={announcement_id}")
                return Announcement._orm_to_obj(orm_obj)
        except Exception as e:
            logger.error(f"更新公告失败: {e}")
            return None

    @staticmethod
    async def delete(announcement_id: int) -> bool:
        try:
            result = await Announcement.update(announcement_id, {"is_active": False})
            if result:
                logger.info(f"软删除公告成功: id={announcement_id}")
                return True
            return False
        except Exception as e:
            logger.error(f"软删除公告失败: {e}")
            return False

    @staticmethod
    async def get_active_announcements() -> List['Announcement']:
        return await Announcement.get_all()

    @staticmethod
    async def get_by_role(role: str) -> List['Announcement']:
        try:
            announcements = await Announcement.get_active_announcements()
            result = []
            for a in announcements:
                if not a.target_roles or role in a.target_roles:
                    result.append(a)
            return result
        except Exception as e:
            logger.error(f"获取角色公告失败: {e}")
            return []

    @staticmethod
    async def mark_as_read(announcement_id: int, user_id: str) -> bool:
        try:
            async with AsyncSessionLocal() as session:
                existing = await session.execute(
                    select(AnnouncementReadModel.id)
                    .where(AnnouncementReadModel.announcement_id == announcement_id,
                           AnnouncementReadModel.user_id == user_id)
                )
                if existing.scalars().first():
                    return True
                read_obj = AnnouncementReadModel(announcement_id=announcement_id, user_id=user_id)
                session.add(read_obj)
                await session.commit()
                logger.info(f"公告已读标记成功: announcement_id={announcement_id}, user_id={user_id}")
                return True
        except Exception as e:
            logger.error(f"标记公告已读失败: {e}")
            return False

    @staticmethod
    async def get_unread_count(user_id: str, role: str) -> int:
        try:
            if role in ("boss", "admin"):
                announcements = await Announcement.get_active_announcements()
            else:
                announcements = await Announcement.get_by_role(role)
            if not announcements:
                return 0
            announcement_ids = [a.id for a in announcements]
            async with AsyncSessionLocal() as session:
                reads_result = await session.execute(
                    select(AnnouncementReadModel.announcement_id)
                    .where(AnnouncementReadModel.user_id == user_id)
                )
                read_ids = set(reads_result.scalars().all())
            return sum(1 for aid in announcement_ids if aid not in read_ids)
        except Exception as e:
            logger.error(f"获取未读公告数量失败: {e}")
            return 0

    @staticmethod
    async def get_unread_announcements(user_id: str, role: str) -> List['Announcement']:
        try:
            if role in ("boss", "admin"):
                announcements = await Announcement.get_active_announcements()
            else:
                announcements = await Announcement.get_by_role(role)
            if not announcements:
                return []
            async with AsyncSessionLocal() as session:
                reads_result = await session.execute(
                    select(AnnouncementReadModel.announcement_id)
                    .where(AnnouncementReadModel.user_id == user_id)
                )
                read_ids = set(reads_result.scalars().all())
            return [a for a in announcements if a.id not in read_ids]
        except Exception as e:
            logger.error(f"获取未读公告列表失败: {e}")
            return []

    @staticmethod
    async def get_read_status_for_user(announcement_ids: List[int], user_id: str) -> dict:
        try:
            if not announcement_ids:
                return {}
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(AnnouncementReadModel.announcement_id, AnnouncementReadModel.read_at)
                    .where(AnnouncementReadModel.user_id == user_id,
                           AnnouncementReadModel.announcement_id.in_(announcement_ids))
                )
                return {r[0]: r[1].isoformat() if r[1] else None for r in result}
        except Exception as e:
            logger.error(f"获取公告已读状态失败: {e}")
            return {}
