import logging
from sqlalchemy import select, delete as sa_delete, func, desc
from app.database import AsyncSessionLocal, Base
from typing import List, Optional
from sqlalchemy import Column, Integer, String, DateTime

logger = logging.getLogger(__name__)

class HRModel(Base):
    __tablename__ = "hrs"

    id = Column(Integer, primary_key=True, index=True)
    hr_name = Column(String, nullable=False)
    feishu_user_id = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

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
    async def get_all() -> List['HR']:
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(select(HRModel).order_by(desc(HRModel.created_at)))
                hrs = []
                for row in result.scalars().all():
                    hrs.append(HR(
                        id=row.id,
                        hr_name=row.hr_name,
                        feishu_user_id=row.feishu_user_id,
                        created_at=row.created_at.isoformat() if row.created_at else None
                    ))
                return hrs
        except Exception as e:
            logger.error(f"获取HR列表失败: {e}")
            return []

    @staticmethod
    async def get_all_names() -> List[str]:
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(select(HRModel.hr_name).order_by(HRModel.hr_name))
                return [r for r in result.scalars().all()]
        except Exception as e:
            logger.error(f"获取HR姓名列表失败: {e}")
            return []

    @staticmethod
    async def get_by_id(hr_id: int) -> Optional['HR']:
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(select(HRModel).where(HRModel.id == hr_id))
                row = result.scalars().first()
                if row:
                    return HR(id=row.id, hr_name=row.hr_name, feishu_user_id=row.feishu_user_id,
                              created_at=row.created_at.isoformat() if row.created_at else None)
                return None
        except Exception as e:
            logger.error(f"获取HR失败: {e}")
            return None

    @staticmethod
    async def get_by_name(hr_name: str) -> Optional['HR']:
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(select(HRModel).where(HRModel.hr_name == hr_name))
                row = result.scalars().first()
                if row:
                    return HR(id=row.id, hr_name=row.hr_name, feishu_user_id=row.feishu_user_id,
                              created_at=row.created_at.isoformat() if row.created_at else None)
                return None
        except Exception as e:
            logger.error(f"获取HR失败: {e}")
            return None

    @staticmethod
    async def create(hr_name: str, feishu_user_id: str = None) -> Optional['HR']:
        try:
            async with AsyncSessionLocal() as session:
                data = HRModel(hr_name=hr_name)
                if feishu_user_id:
                    data.feishu_user_id = feishu_user_id
                session.add(data)
                await session.commit()
                await session.refresh(data)
                logger.info(f"创建HR成功: {hr_name}")
                return HR(id=data.id, hr_name=data.hr_name, feishu_user_id=data.feishu_user_id,
                          created_at=data.created_at.isoformat() if data.created_at else None)
        except Exception as e:
            logger.error(f"创建HR失败: {e}")
            return None

    @staticmethod
    async def update(hr_id: int, hr_name: str = None, feishu_user_id: str = None) -> Optional['HR']:
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(select(HRModel).where(HRModel.id == hr_id))
                data = result.scalars().first()
                if not data:
                    return None
                if hr_name is not None:
                    data.hr_name = hr_name
                if feishu_user_id is not None:
                    data.feishu_user_id = feishu_user_id
                await session.commit()
                await session.refresh(data)
                logger.info(f"更新HR成功: id={hr_id}")
                return HR(id=data.id, hr_name=data.hr_name, feishu_user_id=data.feishu_user_id,
                          created_at=data.created_at.isoformat() if data.created_at else None)
        except Exception as e:
            logger.error(f"更新HR失败: {e}")
            return None

    @staticmethod
    async def delete(hr_id: int) -> bool:
        try:
            async with AsyncSessionLocal() as session:
                await session.execute(sa_delete(HRModel).where(HRModel.id == hr_id))
                await session.commit()
                logger.info(f"删除HR成功: id={hr_id}")
                return True
        except Exception as e:
            logger.error(f"删除HR失败: {e}")
            return False

    @staticmethod
    async def get_feishu_user_id(hr_name: str) -> Optional[str]:
        hr = await HR.get_by_name(hr_name)
        if hr and hr.feishu_user_id:
            return hr.feishu_user_id
        return None
