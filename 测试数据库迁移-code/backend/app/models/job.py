import logging
from sqlalchemy import select, delete as sa_delete, func, desc
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import AsyncSessionLocal, Base
from typing import List, Dict, Optional
from sqlalchemy import Column, Integer, String, Text, DateTime

logger = logging.getLogger(__name__)

class JobModel(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    salary_range = Column(String, default="")
    description = Column(Text, nullable=True)
    requirements = Column(Text, nullable=True)
    department = Column(String, default="")
    job_category = Column(String, default="")
    experience = Column(String, default="")
    education = Column(String, default="")
    status = Column(String, default="online")
    interview_rounds = Column(String, default="initial_and_retest")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class Job:
    def __init__(self, id: int, title: str, salary_range: str = "", description: str = "",
                 requirements: str = "", department: str = "", job_category: str = "",
                 experience: str = "", education: str = "", status: str = "online",
                 interview_rounds: str = "initial_and_retest", created_at: str = None):
        self.id = id
        self.title = title
        self.salary_range = salary_range or ""
        self.description = description
        self.requirements = requirements
        self.department = department
        self.job_category = job_category or ""
        self.experience = experience
        self.education = education
        self.status = status
        self.interview_rounds = interview_rounds
        self.created_at = created_at

    @classmethod
    def _orm_to_obj(cls, orm_obj) -> 'Job':
        return cls(
            id=orm_obj.id,
            title=orm_obj.title,
            salary_range=orm_obj.salary_range or "",
            description=orm_obj.description,
            requirements=orm_obj.requirements,
            department=orm_obj.department,
            job_category=orm_obj.job_category or "",
            experience=orm_obj.experience,
            education=orm_obj.education,
            status=orm_obj.status or "online",
            interview_rounds=orm_obj.interview_rounds or "initial_and_retest",
            created_at=orm_obj.created_at.isoformat() if orm_obj.created_at else None
        )

    @classmethod
    def create_table(cls):
        pass

    @classmethod
    async def create(cls, title: str, salary_range: str = "", description: str = "",
                     requirements: str = "", department: str = "", job_category: str = "",
                     experience: str = "", education: str = "") -> Optional['Job']:
        try:
            async with AsyncSessionLocal() as session:
                orm_obj = JobModel(
                    title=title,
                    salary_range=salary_range or "",
                    description=description,
                    requirements=requirements,
                    department=department,
                    job_category=job_category or "",
                    experience=experience or "",
                    education=education or ""
                )
                session.add(orm_obj)
                await session.commit()
                await session.refresh(orm_obj)
                logger.info(f"创建岗位成功，ID={orm_obj.id}")
                return cls._orm_to_obj(orm_obj)
        except Exception as e:
            logger.error(f"创建岗位失败: {str(e)}")
            raise Exception(f"创建岗位失败: {str(e)}")

    @classmethod
    async def get_by_id(cls, id: int) -> Optional['Job']:
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(select(JobModel).where(JobModel.id == id))
                orm_obj = result.scalars().first()
                if not orm_obj:
                    return None
                return cls._orm_to_obj(orm_obj)
        except Exception as e:
            logger.error(f"获取岗位ID={id}失败: {str(e)}")
            raise Exception(f"获取岗位详情失败: {str(e)}")

    @classmethod
    async def get_all(cls, search: str = None, online_only: bool = False) -> List['Job']:
        try:
            async with AsyncSessionLocal() as session:
                query = select(JobModel)
                if online_only:
                    query = query.where(JobModel.status == "online")
                if search:
                    query = query.where(
                        (JobModel.title.ilike(f"%{search}%")) |
                        (JobModel.description.ilike(f"%{search}%")) |
                        (JobModel.department.ilike(f"%{search}%"))
                    )
                query = query.order_by(desc(JobModel.created_at))
                result = await session.execute(query)
                jobs = [cls._orm_to_obj(j) for j in result.scalars().all()]
                logger.info(f"获取岗位列表成功，共{len(jobs)}条")
                return jobs
        except Exception as e:
            logger.error(f"获取岗位列表失败: {str(e)}")
            raise Exception(f"获取岗位列表失败: {str(e)}")

    @classmethod
    async def get_by_category(cls, category: str, online_only: bool = False) -> List['Job']:
        try:
            async with AsyncSessionLocal() as session:
                query = select(JobModel).where(JobModel.job_category == category)
                if online_only:
                    query = query.where(JobModel.status == "online")
                query = query.order_by(desc(JobModel.created_at))
                result = await session.execute(query)
                jobs = [cls._orm_to_obj(j) for j in result.scalars().all()]
                logger.info(f"获取岗位分类={category}成功，共{len(jobs)}条")
                return jobs
        except Exception as e:
            logger.error(f"获取岗位分类失败: {str(e)}")
            raise Exception(f"获取岗位列表失败: {str(e)}")

    async def update(self, title: str = None, salary_range: str = "", description: str = "",
                     requirements: str = "", department: str = "", job_category: str = "",
                     experience: str = "", education: str = "", status: str = None) -> 'Job':
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(select(JobModel).where(JobModel.id == self.id))
                orm_obj = result.scalars().first()
                if not orm_obj:
                    return self
                if title is not None: orm_obj.title = title
                if salary_range is not None: orm_obj.salary_range = salary_range or ""
                if description is not None: orm_obj.description = description
                if requirements is not None: orm_obj.requirements = requirements
                if department is not None: orm_obj.department = department
                if job_category is not None: orm_obj.job_category = job_category
                if experience is not None: orm_obj.experience = experience
                if education is not None: orm_obj.education = education
                if status is not None: orm_obj.status = status
                await session.commit()
                await session.refresh(orm_obj)
                updated = Job._orm_to_obj(orm_obj)
                self.title = updated.title
                self.salary_range = updated.salary_range
                self.description = updated.description
                self.requirements = updated.requirements
                self.department = updated.department
                self.job_category = updated.job_category
                self.experience = updated.experience
                self.education = updated.education
                self.status = updated.status
                return self
        except Exception as e:
            logger.error(f"更新岗位失败: {str(e)}")
            raise Exception(f"更新岗位失败: {str(e)}")

    @classmethod
    async def update_status(cls, job_id: int, status: str) -> Optional['Job']:
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(select(JobModel).where(JobModel.id == job_id))
                orm_obj = result.scalars().first()
                if not orm_obj:
                    return None
                orm_obj.status = status
                await session.commit()
                await session.refresh(orm_obj)
                logger.info(f"更新岗位状态成功，ID={job_id}, status={status}")
                return cls._orm_to_obj(orm_obj)
        except Exception as e:
            logger.error(f"更新岗位状态失败: {str(e)}")
            raise Exception(f"更新岗位状态失败: {str(e)}")

    async def delete(self):
        try:
            async with AsyncSessionLocal() as session:
                await session.execute(sa_delete(JobModel).where(JobModel.id == self.id))
                await session.commit()
                logger.info(f"删除岗位成功，ID={self.id}")
        except Exception as e:
            logger.error(f"删除岗位失败: {str(e)}")
            raise Exception(f"删除岗位失败: {str(e)}")

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "title": self.title,
            "salary_range": self.salary_range,
            "description": self.description,
            "requirements": self.requirements,
            "department": self.department,
            "job_category": self.job_category,
            "experience": self.experience,
            "education": self.education,
            "status": self.status,
            "interview_rounds": self.interview_rounds,
            "created_at": self.created_at
        }
