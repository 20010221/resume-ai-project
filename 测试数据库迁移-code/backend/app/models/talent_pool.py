import logging
from datetime import datetime
from sqlalchemy import select, delete as sa_delete, func, desc
from app.database import AsyncSessionLocal, Base
from app.schemas.talent_pool import TalentPoolCreate, TalentPoolUpdate, TalentPoolResponse
from sqlalchemy import Column, Integer, String, Float, Text, DateTime

logger = logging.getLogger(__name__)

class TalentPoolModel(Base):
    __tablename__ = "talent_pool"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    category = Column(String, default="hiring_reserve")
    status = Column(String, default="active")
    job_id = Column(Integer, nullable=True)
    skills = Column(Text, nullable=True)
    score = Column(Float, nullable=True)
    source_candidate_id = Column(Integer, nullable=True)
    notes = Column(Text, nullable=True)
    blacklist_reason = Column(Text, nullable=True)
    interview_feedback = Column(Text, nullable=True)
    hr_approval_comment = Column(Text, nullable=True)
    interviewer_approval_comment = Column(Text, nullable=True)
    boss_approval_comment = Column(Text, nullable=True)
    hired_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=True)

class TalentPool:
    @staticmethod
    def _orm_to_response(orm_obj) -> TalentPoolResponse:
        return TalentPoolResponse(
            id=orm_obj.id,
            name=orm_obj.name,
            email=orm_obj.email,
            phone=orm_obj.phone,
            category=orm_obj.category or "hiring_reserve",
            status=orm_obj.status or "active",
            job_id=orm_obj.job_id,
            skills=orm_obj.skills,
            score=orm_obj.score,
            source_candidate_id=orm_obj.source_candidate_id,
            notes=orm_obj.notes,
            blacklist_reason=orm_obj.blacklist_reason,
            interview_feedback=orm_obj.interview_feedback,
            hr_approval_comment=orm_obj.hr_approval_comment,
            interviewer_approval_comment=orm_obj.interviewer_approval_comment,
            boss_approval_comment=orm_obj.boss_approval_comment,
            hired_at=orm_obj.hired_at.isoformat() if orm_obj.hired_at else None,
            created_at=orm_obj.created_at.isoformat() if orm_obj.created_at else None,
            updated_at=orm_obj.updated_at.isoformat() if orm_obj.updated_at else None
        )

    @staticmethod
    async def get_all():
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(select(TalentPoolModel).order_by(desc(TalentPoolModel.created_at)))
                logger.info(f"获取人才库列表成功，共{len(result.scalars().all())}条")
                result = await session.execute(select(TalentPoolModel).order_by(desc(TalentPoolModel.created_at)))
                return [TalentPool._orm_to_response(t) for t in result.scalars().all()]
        except Exception as e:
            logger.error(f"获取人才库列表失败: {str(e)}")
            raise Exception(f"获取人才库列表失败: {str(e)}")

    @staticmethod
    async def get_filtered(category=None, status=None, job_id=None, skills=None, score_min=None, score_max=None, name=None):
        try:
            async with AsyncSessionLocal() as session:
                query = select(TalentPoolModel)
                if category:
                    query = query.where(TalentPoolModel.category == category)
                if status:
                    query = query.where(TalentPoolModel.status == status)
                else:
                    query = query.where(TalentPoolModel.status == "active")
                if job_id:
                    query = query.where(TalentPoolModel.job_id == job_id)
                if skills:
                    query = query.where(TalentPoolModel.skills.ilike(f"%{skills}%"))
                if score_min is not None:
                    query = query.where(TalentPoolModel.score >= score_min)
                if score_max is not None:
                    query = query.where(TalentPoolModel.score <= score_max)
                if name:
                    query = query.where(TalentPoolModel.name.ilike(f"%{name}%"))
                query = query.order_by(desc(TalentPoolModel.created_at))
                result = await session.execute(query)
                return [TalentPool._orm_to_response(t) for t in result.scalars().all()]
        except Exception as e:
            logger.error(f"筛选人才库列表失败: {str(e)}")
            raise Exception(f"筛选人才库列表失败: {str(e)}")

    @staticmethod
    async def get_by_id(talent_id):
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(select(TalentPoolModel).where(TalentPoolModel.id == talent_id))
                r = result.scalars().first()
                if not r:
                    return None
                return TalentPool._orm_to_response(r)
        except Exception as e:
            logger.error(f"获取人才库ID={talent_id}失败: {str(e)}")
            raise Exception(f"获取人才库详情失败: {str(e)}")

    @staticmethod
    async def create(talent: TalentPoolCreate):
        try:
            async with AsyncSessionLocal() as session:
                orm_obj = TalentPoolModel(
                    name=talent.name,
                    email=talent.email,
                    phone=talent.phone,
                    category=talent.category or "hiring_reserve",
                    status=talent.status or "active",
                    job_id=talent.job_id,
                    skills=talent.skills,
                    score=talent.score,
                    source_candidate_id=talent.source_candidate_id,
                    notes=talent.notes,
                    blacklist_reason=talent.blacklist_reason,
                    interview_feedback=talent.interview_feedback,
                    hr_approval_comment=talent.hr_approval_comment,
                    interviewer_approval_comment=talent.interviewer_approval_comment,
                    boss_approval_comment=talent.boss_approval_comment,
                    hired_at=talent.hired_at
                )
                session.add(orm_obj)
                await session.commit()
                await session.refresh(orm_obj)
                logger.info(f"创建人才库记录成功，ID={orm_obj.id}")
                return TalentPool._orm_to_response(orm_obj)
        except Exception as e:
            logger.error(f"创建人才库记录失败: {str(e)}")
            raise Exception(f"创建人才库记录失败: {str(e)}")

    @staticmethod
    async def update(talent_id, talent: TalentPoolUpdate):
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(select(TalentPoolModel).where(TalentPoolModel.id == talent_id))
                orm_obj = result.scalars().first()
                if not orm_obj:
                    return await TalentPool.get_by_id(talent_id)
                field_map = {
                    "name": talent.name,
                    "email": talent.email,
                    "phone": talent.phone,
                    "category": talent.category,
                    "status": talent.status,
                    "job_id": talent.job_id,
                    "skills": talent.skills,
                    "score": talent.score,
                    "notes": talent.notes,
                    "blacklist_reason": talent.blacklist_reason,
                    "hired_at": talent.hired_at,
                }
                for field, value in field_map.items():
                    if value is not None:
                        setattr(orm_obj, field, value)
                await session.commit()
                await session.refresh(orm_obj)
                logger.info(f"更新人才库记录成功，ID={talent_id}")
                return TalentPool._orm_to_response(orm_obj)
        except Exception as e:
            logger.error(f"更新人才库记录失败: {str(e)}")
            raise Exception(f"更新人才库记录失败: {str(e)}")

    @staticmethod
    async def delete(talent_id):
        try:
            async with AsyncSessionLocal() as session:
                await session.execute(sa_delete(TalentPoolModel).where(TalentPoolModel.id == talent_id))
                await session.commit()
                logger.info(f"删除人才库记录成功，ID={talent_id}")
                return True
        except Exception as e:
            logger.error(f"删除人才库记录失败: {str(e)}")
            raise Exception(f"删除人才库记录失败: {str(e)}")

    @staticmethod
    async def get_stats():
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(select(TalentPoolModel.category, TalentPoolModel.status))
                rows = result.all()
                hiring_reserve_count = 0
                outsource_count = 0
                blacklisted_count = 0
                for row in rows:
                    if row[1] == "blacklisted":
                        blacklisted_count += 1
                    elif row[0] == "hiring_reserve":
                        hiring_reserve_count += 1
                    elif row[0] == "outsource":
                        outsource_count += 1
                total = len(rows)
                return {
                    "total": total,
                    "hiring_reserve": hiring_reserve_count,
                    "outsource": outsource_count,
                    "blacklisted": blacklisted_count
                }
        except Exception as e:
            logger.error(f"获取人才库统计数据失败: {str(e)}")
            return {"total": 0, "hiring_reserve": 0, "outsource": 0, "blacklisted": 0}

    @staticmethod
    async def check_duplicate(source_candidate_id, status="active"):
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(TalentPoolModel.id).where(
                        TalentPoolModel.source_candidate_id == source_candidate_id,
                        TalentPoolModel.status == status
                    )
                )
                return result.scalars().first() is not None
        except Exception as e:
            logger.error(f"检查人才库重复失败: {str(e)}")
            return False

    @staticmethod
    async def clear_blacklist_reason(talent_id):
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(TalentPoolModel).where(TalentPoolModel.id == talent_id)
                )
                orm_obj = result.scalars().first()
                if orm_obj:
                    orm_obj.blacklist_reason = None
                    await session.commit()
                    logger.info(f"清除黑名单原因成功，ID={talent_id}")
                return True
        except Exception as e:
            logger.error(f"清除黑名单原因失败: {str(e)}")
            raise Exception(f"清除黑名单原因失败: {str(e)}")
