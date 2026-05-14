import logging
from sqlalchemy import select, delete as sa_delete, func, desc
from app.database import AsyncSessionLocal, Base
from typing import List, Optional
from sqlalchemy import Column, Integer, String, Boolean, DateTime
from datetime import datetime

logger = logging.getLogger(__name__)

class HRInterviewerModel(Base):
    __tablename__ = "hr_interviewers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    department = Column(String, nullable=True)
    contact = Column(String, nullable=True)
    feishu_user_id = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=True)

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
    async def get_all() -> List['HRInterviewer']:
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(select(HRInterviewerModel).order_by(desc(HRInterviewerModel.created_at)))
                return [HRInterviewer(id=r.id, name=r.name, department=r.department, contact=r.contact,
                                       feishu_user_id=r.feishu_user_id, is_active=r.is_active,
                                       created_at=r.created_at.isoformat() if r.created_at else None,
                                       updated_at=r.updated_at.isoformat() if r.updated_at else None)
                        for r in result.scalars().all()]
        except Exception as e:
            logger.error(f"获取面试官列表失败: {e}")
            return []

    @staticmethod
    async def get_by_id(interviewer_id: int) -> Optional['HRInterviewer']:
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(select(HRInterviewerModel).where(HRInterviewerModel.id == interviewer_id))
                r = result.scalars().first()
                if r:
                    return HRInterviewer(id=r.id, name=r.name, department=r.department, contact=r.contact,
                                          feishu_user_id=r.feishu_user_id, is_active=r.is_active,
                                          created_at=r.created_at.isoformat() if r.created_at else None,
                                          updated_at=r.updated_at.isoformat() if r.updated_at else None)
                return None
        except Exception as e:
            logger.error(f"获取面试官失败: {e}")
            return None

    @staticmethod
    async def get_by_name(name: str) -> Optional['HRInterviewer']:
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(select(HRInterviewerModel).where(HRInterviewerModel.name == name))
                r = result.scalars().first()
                if r:
                    return HRInterviewer(id=r.id, name=r.name, department=r.department, contact=r.contact,
                                          feishu_user_id=r.feishu_user_id, is_active=r.is_active,
                                          created_at=r.created_at.isoformat() if r.created_at else None,
                                          updated_at=r.updated_at.isoformat() if r.updated_at else None)
                return None
        except Exception as e:
            logger.error(f"获取面试官失败: {e}")
            return None

    @staticmethod
    async def get_active_interviewers() -> List['HRInterviewer']:
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(HRInterviewerModel).where(HRInterviewerModel.is_active == True).order_by(HRInterviewerModel.name)
                )
                return [HRInterviewer(id=r.id, name=r.name, department=r.department, contact=r.contact,
                                       feishu_user_id=r.feishu_user_id, is_active=r.is_active,
                                       created_at=r.created_at.isoformat() if r.created_at else None,
                                       updated_at=r.updated_at.isoformat() if r.updated_at else None)
                        for r in result.scalars().all()]
        except Exception as e:
            logger.error(f"获取在职面试官列表失败: {e}")
            return []

    @staticmethod
    async def create(name: str, department: str = None, contact: str = None,
                     feishu_user_id: str = None) -> Optional['HRInterviewer']:
        try:
            async with AsyncSessionLocal() as session:
                data = HRInterviewerModel(name=name)
                if department is not None: data.department = department
                if contact is not None: data.contact = contact
                if feishu_user_id is not None: data.feishu_user_id = feishu_user_id
                session.add(data)
                await session.commit()
                await session.refresh(data)
                logger.info(f"创建面试官成功: {name}")
                return HRInterviewer(id=data.id, name=data.name, department=data.department, contact=data.contact,
                                      feishu_user_id=data.feishu_user_id, is_active=data.is_active,
                                      created_at=data.created_at.isoformat() if data.created_at else None,
                                      updated_at=data.updated_at.isoformat() if data.updated_at else None)
        except Exception as e:
            logger.error(f"创建面试官异常: {str(e)}")
            return None

    @staticmethod
    async def update(interviewer_id: int, name: str = None, department: str = None,
                     contact: str = None, feishu_user_id: str = None,
                     is_active: bool = None) -> Optional['HRInterviewer']:
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(select(HRInterviewerModel).where(HRInterviewerModel.id == interviewer_id))
                data = result.scalars().first()
                if not data:
                    return None
                if name is not None: data.name = name
                if department is not None: data.department = department
                if contact is not None: data.contact = contact
                if feishu_user_id is not None: data.feishu_user_id = feishu_user_id
                if is_active is not None: data.is_active = is_active
                data.updated_at = datetime.now()
                await session.commit()
                await session.refresh(data)
                logger.info(f"更新面试官成功: id={interviewer_id}")
                return HRInterviewer(id=data.id, name=data.name, department=data.department, contact=data.contact,
                                      feishu_user_id=data.feishu_user_id, is_active=data.is_active,
                                      created_at=data.created_at.isoformat() if data.created_at else None,
                                      updated_at=data.updated_at.isoformat() if data.updated_at else None)
        except Exception as e:
            logger.error(f"更新面试官失败: {e}")
            return None

    @staticmethod
    async def delete(interviewer_id: int) -> bool:
        result = await HRInterviewer.update(interviewer_id, is_active=False)
        return result is not None

    @staticmethod
    async def get_feishu_user_id(name: str) -> Optional[str]:
        interviewer = await HRInterviewer.get_by_name(name)
        if interviewer and interviewer.feishu_user_id:
            return interviewer.feishu_user_id
        return None
