import logging
from sqlalchemy import select, update as sa_update, delete as sa_delete, func, desc
from app.database import AsyncSessionLocal, Base
from typing import List, Dict, Optional
from sqlalchemy import Column, Integer, String, Boolean, DateTime

logger = logging.getLogger(__name__)

class JobInterviewerModel(Base):
    __tablename__ = "job_interviewers"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, nullable=True, index=True)
    interviewer_name = Column(String, nullable=False)
    interviewer_type = Column(String, default="初试面试官")
    is_default = Column(Boolean, default=False)
    feishu_user_id = Column(String, nullable=True)
    department = Column(String, nullable=True)
    contact = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class JobInterviewer:
    def __init__(self, id: int, job_id: int, interviewer_name: str, interviewer_type: str = "初试面试官",
                 is_default: bool = False, feishu_user_id: str = None, department: str = None,
                 contact: str = None, created_at: str = None):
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
    def _orm_to_obj(orm_obj) -> 'JobInterviewer':
        return JobInterviewer(
            id=orm_obj.id,
            job_id=orm_obj.job_id,
            interviewer_name=orm_obj.interviewer_name,
            interviewer_type=orm_obj.interviewer_type or "初试面试官",
            is_default=orm_obj.is_default or False,
            feishu_user_id=orm_obj.feishu_user_id,
            department=orm_obj.department,
            contact=orm_obj.contact,
            created_at=orm_obj.created_at.isoformat() if orm_obj.created_at else None
        )

    @staticmethod
    async def get_by_job_id(job_id: int) -> List['JobInterviewer']:
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(JobInterviewerModel).where(JobInterviewerModel.job_id == job_id)
                    .order_by(desc(JobInterviewerModel.is_default))
                )
                return [JobInterviewer._orm_to_obj(r) for r in result.scalars().all()]
        except Exception as e:
            logger.error(f"获取岗位面试官列表失败: {str(e)}")
            raise Exception(f"获取岗位面试官列表失败: {str(e)}")

    @staticmethod
    async def get_default_interviewer(job_id: int) -> Optional[str]:
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(JobInterviewerModel.interviewer_name)
                    .where(JobInterviewerModel.job_id == job_id, JobInterviewerModel.is_default == True)
                )
                name = result.scalars().first()
                if name:
                    return name
                result = await session.execute(
                    select(JobInterviewerModel.interviewer_name)
                    .where(JobInterviewerModel.job_id == job_id).limit(1)
                )
                return result.scalars().first()
        except Exception as e:
            logger.error(f"获取默认面试官失败: {str(e)}")
            return None

    @staticmethod
    async def create(job_id: int, interviewer_name: str, is_default: bool = False,
                     feishu_user_id: str = None, interviewer_type: str = "初试面试官",
                     department: str = None, contact: str = None) -> Optional['JobInterviewer']:
        try:
            async with AsyncSessionLocal() as session:
                if is_default:
                    await session.execute(
                        sa_update(JobInterviewerModel)
                        .where(JobInterviewerModel.job_id == job_id)
                        .values(is_default=False)
                    )
                orm_obj = JobInterviewerModel(
                    job_id=job_id,
                    interviewer_name=interviewer_name,
                    is_default=is_default,
                    feishu_user_id=feishu_user_id,
                    interviewer_type=interviewer_type,
                    department=department,
                    contact=contact
                )
                session.add(orm_obj)
                await session.commit()
                await session.refresh(orm_obj)
                logger.info(f"创建面试官成功，ID={orm_obj.id}")
                return JobInterviewer._orm_to_obj(orm_obj)
        except Exception as e:
            logger.error(f"创建面试官失败: {str(e)}")
            raise Exception(f"创建面试官失败: {str(e)}")

    @staticmethod
    async def update(interviewer_id: int, interviewer_name: str = None, is_default: bool = None,
                     feishu_user_id: str = None, interviewer_type: str = None,
                     department: str = None, contact: str = None) -> Optional['JobInterviewer']:
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(JobInterviewerModel).where(JobInterviewerModel.id == interviewer_id)
                )
                orm_obj = result.scalars().first()
                if not orm_obj:
                    return None
                if interviewer_name is not None:
                    orm_obj.interviewer_name = interviewer_name
                if is_default is not None:
                    orm_obj.is_default = is_default
                if feishu_user_id is not None:
                    orm_obj.feishu_user_id = feishu_user_id
                if interviewer_type is not None:
                    orm_obj.interviewer_type = interviewer_type
                if department is not None:
                    orm_obj.department = department
                if contact is not None:
                    orm_obj.contact = contact
                if is_default:
                    existing = await session.execute(
                        select(JobInterviewerModel.job_id).where(JobInterviewerModel.id == interviewer_id)
                    )
                    job_id = existing.scalars().first()
                    if job_id:
                        await session.execute(
                            sa_update(JobInterviewerModel)
                            .where(JobInterviewerModel.job_id == job_id)
                            .values(is_default=False)
                        )
                await session.commit()
                await session.refresh(orm_obj)
                logger.info(f"更新面试官成功，ID={interviewer_id}")
                return JobInterviewer._orm_to_obj(orm_obj)
        except Exception as e:
            logger.error(f"更新面试官失败: {str(e)}")
            raise Exception(f"更新面试官失败: {str(e)}")

    @staticmethod
    async def delete(interviewer_id: int) -> bool:
        try:
            async with AsyncSessionLocal() as session:
                await session.execute(sa_delete(JobInterviewerModel).where(JobInterviewerModel.id == interviewer_id))
                await session.commit()
                logger.info(f"删除面试官成功，ID={interviewer_id}")
                return True
        except Exception as e:
            logger.error(f"删除面试官失败: {str(e)}")
            raise Exception(f"删除面试官失败: {str(e)}")

    @staticmethod
    async def get_by_id(interviewer_id: int) -> Optional['JobInterviewer']:
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(JobInterviewerModel).where(JobInterviewerModel.id == interviewer_id)
                )
                orm_obj = result.scalars().first()
                if not orm_obj:
                    return None
                return JobInterviewer._orm_to_obj(orm_obj)
        except Exception as e:
            logger.error(f"获取面试官详情失败: {str(e)}")
            raise Exception(f"获取面试官详情失败: {str(e)}")

    @staticmethod
    async def get_all_interviewers() -> List[str]:
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(select(JobInterviewerModel.interviewer_name))
                names = list(set(result.scalars().all()))
                names.sort()
                return names
        except Exception as e:
            logger.error(f"获取所有面试官失败: {str(e)}")
            return []

    @staticmethod
    async def get_all() -> List['JobInterviewer']:
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(JobInterviewerModel).order_by(JobInterviewerModel.job_id, desc(JobInterviewerModel.is_default))
                )
                return [JobInterviewer._orm_to_obj(r) for r in result.scalars().all()]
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

    @staticmethod
    async def get_by_job_id_including_general(job_id: int) -> List['JobInterviewer']:
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(JobInterviewerModel).where(
                        (JobInterviewerModel.job_id == job_id) | (JobInterviewerModel.job_id == None)
                    ).order_by(desc(JobInterviewerModel.is_default))
                )
                return [JobInterviewer._orm_to_obj(r) for r in result.scalars().all()]
        except Exception as e:
            logger.error(f"获取岗位面试官(含通用)列表失败: {str(e)}")
            raise Exception(f"获取岗位面试官(含通用)列表失败: {str(e)}")

    @staticmethod
    async def get_by_job_id_and_type(job_id: int, interviewer_type: str) -> List['JobInterviewer']:
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(JobInterviewerModel).where(
                        JobInterviewerModel.job_id == job_id,
                        JobInterviewerModel.interviewer_type == interviewer_type
                    ).order_by(desc(JobInterviewerModel.is_default))
                )
                return [JobInterviewer._orm_to_obj(r) for r in result.scalars().all()]
        except Exception as e:
            logger.error(f"获取岗位面试官(按类型)列表失败: {str(e)}")
            raise Exception(f"获取岗位面试官(按类型)列表失败: {str(e)}")

    @staticmethod
    async def get_by_name(name: str) -> List['JobInterviewer']:
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(JobInterviewerModel).where(JobInterviewerModel.interviewer_name == name)
                )
                return [JobInterviewer._orm_to_obj(r) for r in result.scalars().all()]
        except Exception as e:
            logger.error(f"获取面试官(按名字)列表失败: {str(e)}")
            raise Exception(f"获取面试官(按名字)列表失败: {str(e)}")

    @staticmethod
    async def create_batch(job_ids: list, interviewer_name: str, interviewer_types: list = None,
                           feishu_user_id: str = None, department: str = None, contact: str = None) -> List['JobInterviewer']:
        try:
            results = []
            async with AsyncSessionLocal() as session:
                types = interviewer_types or ["初试面试官"]
                for job_id in job_ids:
                    for itype in types:
                        orm_obj = JobInterviewerModel(
                            job_id=job_id,
                            interviewer_name=interviewer_name,
                            interviewer_type=itype,
                            feishu_user_id=feishu_user_id,
                            department=department,
                            contact=contact
                        )
                        session.add(orm_obj)
                        results.append(orm_obj)
                await session.commit()
                for obj in results:
                    await session.refresh(obj)
                return [JobInterviewer._orm_to_obj(r) for r in results]
        except Exception as e:
            logger.error(f"批量创建面试官失败: {str(e)}")
            raise Exception(f"批量创建面试官失败: {str(e)}")

    @staticmethod
    async def batch_update_by_name(old_name: str, job_ids: list = None, interviewer_types: list = None,
                                    feishu_user_id: str = None, department: str = None, contact: str = None) -> List['JobInterviewer']:
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(JobInterviewerModel).where(JobInterviewerModel.interviewer_name == old_name)
                )
                records = result.scalars().all()
                for orm_obj in records:
                    if feishu_user_id is not None:
                        orm_obj.feishu_user_id = feishu_user_id
                    if department is not None:
                        orm_obj.department = department
                    if contact is not None:
                        orm_obj.contact = contact
                await session.commit()
                for orm_obj in records:
                    await session.refresh(orm_obj)
                return [JobInterviewer._orm_to_obj(r) for r in records]
        except Exception as e:
            logger.error(f"批量更新面试官失败: {str(e)}")
            raise Exception(f"批量更新面试官失败: {str(e)}")
