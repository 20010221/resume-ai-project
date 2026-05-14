import logging
from datetime import datetime
from sqlalchemy import select, delete, func, desc
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import AsyncSessionLocal, Base
from app.schemas.candidate import CandidateCreate, CandidateUpdate, CandidateResponse
from app.models.interview import InterviewModel
from sqlalchemy import Column, Integer, String, Float, Text, DateTime, JSON
from sqlalchemy.orm import DeclarativeBase

logger = logging.getLogger(__name__)

class CandidateModel(Base):
    __tablename__ = "candidates"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    job_category = Column(String, nullable=True)
    job_id = Column(Integer, nullable=True)
    resume_path = Column(Text, nullable=True)
    status = Column(String, default="待筛选")
    read_status = Column(String, default="未读")
    score = Column(Float, nullable=True)
    education = Column(String, nullable=True)
    major = Column(String, nullable=True)
    work_years = Column(String, nullable=True)
    skills = Column(Text, nullable=True)
    score_reason = Column(Text, nullable=True)
    score_highlights = Column(Text, nullable=True)
    score_concerns = Column(Text, nullable=True)
    recommendation = Column(String, nullable=True)
    processing_status = Column(String, default="pending")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    status_changed_at = Column(DateTime(timezone=True), nullable=True)
    hr_name = Column(String, nullable=True)
    attachments = Column(JSON, default=list)

class Candidate:
    @staticmethod
    def _orm_to_response(orm_obj) -> CandidateResponse:
        return CandidateResponse(
            id=orm_obj.id,
            name=orm_obj.name,
            email=orm_obj.email,
            phone=orm_obj.phone,
            job_category=orm_obj.job_category,
            job_id=orm_obj.job_id,
            resume_path=orm_obj.resume_path,
            status=orm_obj.status,
            read_status=orm_obj.read_status or "未读",
            score=orm_obj.score,
            education=orm_obj.education,
            major=orm_obj.major,
            work_years=orm_obj.work_years,
            skills=orm_obj.skills,
            score_reason=orm_obj.score_reason,
            score_highlights=orm_obj.score_highlights,
            score_concerns=orm_obj.score_concerns,
            recommendation=orm_obj.recommendation,
            processing_status=orm_obj.processing_status or "pending",
            created_at=orm_obj.created_at.isoformat() if orm_obj.created_at else None,
            attachments=orm_obj.attachments or []
        )

    @staticmethod
    async def get_all():
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(CandidateModel).order_by(desc(CandidateModel.created_at))
                )
                candidates = result.scalars().all()
                logger.info(f"获取候选人列表成功，共{len(candidates)}条")
                return [Candidate._orm_to_response(c) for c in candidates]
        except Exception as e:
            logger.error(f"获取候选人列表失败: {str(e)}")
            raise Exception(f"获取候选人列表失败: {str(e)}")

    @staticmethod
    async def get_by_id(candidate_id):
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(CandidateModel).where(CandidateModel.id == candidate_id)
                )
                candidate = result.scalars().first()
                if not candidate:
                    return None
                logger.info(f"获取候选人ID={candidate_id}成功")
                return Candidate._orm_to_response(candidate)
        except Exception as e:
            logger.error(f"获取候选人ID={candidate_id}失败: {str(e)}")
            raise Exception(f"获取候选人详情失败: {str(e)}")

    @staticmethod
    async def get_by_email(email: str):
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(CandidateModel).where(CandidateModel.email == email)
                )
                candidate = result.scalars().first()
                if not candidate:
                    return None
                logger.info(f"获取候选人email={email}成功")
                return Candidate._orm_to_response(candidate)
        except Exception as e:
            logger.error(f"获取候选人email={email}失败: {str(e)}")
            return None

    @staticmethod
    async def create(candidate: CandidateCreate):
        try:
            async with AsyncSessionLocal() as session:
                orm_obj = CandidateModel(
                    name=candidate.name,
                    email=candidate.email,
                    phone=candidate.phone,
                    job_category=candidate.job_category,
                    job_id=candidate.job_id,
                    resume_path=candidate.resume_path,
                    status=candidate.status or "待筛选",
                    read_status=candidate.read_status or "未读",
                    education=candidate.education,
                    major=candidate.major,
                    work_years=candidate.work_years,
                    skills=candidate.skills,
                    processing_status=candidate.processing_status or "pending"
                )
                session.add(orm_obj)
                await session.commit()
                await session.refresh(orm_obj)
                logger.info(f"创建候选人成功，ID={orm_obj.id}")
                return Candidate._orm_to_response(orm_obj)
        except Exception as e:
            logger.error(f"创建候选人失败: {str(e)}")
            raise Exception(f"创建候选人失败: {str(e)}")

    @staticmethod
    async def update(candidate_id, candidate: CandidateUpdate):
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(CandidateModel).where(CandidateModel.id == candidate_id)
                )
                orm_obj = result.scalars().first()
                if not orm_obj:
                    return None

                field_map = {
                    "name": candidate.name,
                    "email": candidate.email,
                    "phone": candidate.phone,
                    "job_category": candidate.job_category,
                    "job_id": candidate.job_id,
                    "status": candidate.status,
                    "read_status": candidate.read_status,
                    "score": candidate.score,
                    "resume_path": candidate.resume_path,
                    "education": candidate.education,
                    "major": candidate.major,
                    "work_years": candidate.work_years,
                    "skills": candidate.skills,
                    "score_reason": candidate.score_reason,
                    "score_highlights": candidate.score_highlights,
                    "score_concerns": candidate.score_concerns,
                    "recommendation": candidate.recommendation,
                    "processing_status": candidate.processing_status,
                }

                for field, value in field_map.items():
                    if value is not None:
                        setattr(orm_obj, field, value)

                orm_obj.status_changed_at = datetime.now()
                await session.commit()
                await session.refresh(orm_obj)
                logger.info(f"更新候选人成功，ID={candidate_id}")
                return Candidate._orm_to_response(orm_obj)
        except Exception as e:
            logger.error(f"更新候选人失败: {str(e)}")
            raise Exception(f"更新候选人失败: {str(e)}")

    @staticmethod
    async def update_status(candidate_id, status):
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(CandidateModel).where(CandidateModel.id == candidate_id)
                )
                orm_obj = result.scalars().first()
                if orm_obj:
                    orm_obj.status = status
                    orm_obj.status_changed_at = datetime.now()
                    await session.commit()
                logger.info(f"更新候选人状态成功，ID={candidate_id}")
        except Exception as e:
            logger.error(f"更新候选人状态失败: {str(e)}")
            raise Exception(f"更新候选人状态失败: {str(e)}")

    @staticmethod
    async def update_resume_path(candidate_id, resume_path):
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(CandidateModel).where(CandidateModel.id == candidate_id)
                )
                orm_obj = result.scalars().first()
                if orm_obj:
                    orm_obj.resume_path = resume_path
                    await session.commit()
                logger.info(f"更新简历路径成功，ID={candidate_id}")
        except Exception as e:
            logger.error(f"更新简历路径失败: {str(e)}")
            raise Exception(f"更新简历路径失败: {str(e)}")

    @staticmethod
    async def delete(candidate_id):
        try:
            async with AsyncSessionLocal() as session:
                await session.execute(
                    delete(InterviewModel).where(InterviewModel.candidate_id == candidate_id)
                )
                await session.execute(
                    delete(CandidateModel).where(CandidateModel.id == candidate_id)
                )
                await session.commit()
                logger.info(f"删除候选人成功，ID={candidate_id}")
                return True
        except Exception as e:
            logger.error(f"删除候选人失败: {str(e)}")
            raise Exception(f"删除候选人失败: {str(e)}")

    @staticmethod
    async def get_stats():
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(select(CandidateModel.status))
                rows = result.scalars().all()
                status_counts = {}
                for status in rows:
                    status_counts[status] = status_counts.get(status, 0) + 1

                count_result = await session.execute(select(func.count(CandidateModel.id)))
                total = count_result.scalar()

                recent_result = await session.execute(
                    select(CandidateModel.id, CandidateModel.name, CandidateModel.status,
                           CandidateModel.score, CandidateModel.created_at)
                    .order_by(desc(CandidateModel.created_at)).limit(5)
                )
                recent = [{"id": r[0], "name": r[1], "status": r[2], "score": r[3],
                           "created_at": r[4].isoformat() if r[4] else None} for r in recent_result]

                logger.info(f"获取统计数据成功，共{total}条候选人")
                return {
                    "total": total,
                    "pending": status_counts.get("待筛选", 0),
                    "passed_initial": status_counts.get("通过初筛", 0),
                    "interview_scheduled": status_counts.get("已安排面试", 0),
                    "interviewing": status_counts.get("面试中", 0),
                    "interviewed": status_counts.get("已面试", 0),
                    "pending_hr_approval": status_counts.get("待HR审批", 0),
                    "pending_director_approval": status_counts.get("待总监审批", 0),
                    "pending_boss_approval": status_counts.get("待老板审批", 0),
                    "passed_interview": status_counts.get("面试通过", 0),
                    "failed_interview": status_counts.get("面试未通过", 0),
                    "rejected": status_counts.get("待淘汰", 0),
                    "recent_candidates": recent
                }
        except Exception as e:
            logger.error(f"获取统计数据失败: {str(e)}")
            raise Exception(f"获取统计数据失败: {str(e)}")

    @staticmethod
    async def get_attachments(candidate_id):
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(CandidateModel.id, CandidateModel.attachments).where(CandidateModel.id == candidate_id)
                )
                row = result.first()
                if not row:
                    return None
                return row[1] or []
        except Exception as e:
            logger.error(f"获取候选人附件失败: {str(e)}")
            raise Exception(f"获取候选人附件失败: {str(e)}")

    @staticmethod
    async def update_attachments(candidate_id, attachments):
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(CandidateModel).where(CandidateModel.id == candidate_id)
                )
                orm_obj = result.scalars().first()
                if not orm_obj:
                    return None
                orm_obj.attachments = attachments
                await session.commit()
                await session.refresh(orm_obj)
                logger.info(f"更新候选人附件成功，ID={candidate_id}")
                return Candidate._orm_to_response(orm_obj)
        except Exception as e:
            logger.error(f"更新候选人附件失败: {str(e)}")
            raise Exception(f"更新候选人附件失败: {str(e)}")
