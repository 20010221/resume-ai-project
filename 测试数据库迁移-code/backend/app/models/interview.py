import logging
from sqlalchemy import select, delete as sa_delete, func, desc
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import AsyncSessionLocal, Base
from app.schemas.interview import InterviewCreate, InterviewUpdate, InterviewResponse
from sqlalchemy import Column, Integer, String, Text, DateTime

logger = logging.getLogger(__name__)

class InterviewModel(Base):
    __tablename__ = "interviews"

    id = Column(Integer, primary_key=True, index=True)
    candidate_id = Column(Integer, nullable=False, index=True)
    interviewer = Column(String, nullable=True)
    interview_date = Column(String, nullable=True)
    interview_type = Column(String, nullable=True)
    feedback = Column(Text, nullable=True)
    result = Column(String, nullable=True)
    rejection_reason = Column(String, nullable=True)
    rejection_details = Column(Text, nullable=True)
    onboarding_date = Column(String, nullable=True)
    approval_status = Column(String, nullable=True)
    hr_name = Column(String, nullable=True)
    hr_approved_by = Column(String, nullable=True)
    hr_approved_at = Column(DateTime(timezone=True), nullable=True)
    hr_approval_comment = Column(Text, nullable=True)
    interviewer_approved_by = Column(String, nullable=True)
    interviewer_approved_at = Column(DateTime(timezone=True), nullable=True)
    interviewer_approval_comment = Column(Text, nullable=True)
    boss_approved_by = Column(String, nullable=True)
    boss_approved_at = Column(DateTime(timezone=True), nullable=True)
    boss_approval_comment = Column(Text, nullable=True)

class Interview:
    @staticmethod
    def _orm_to_response(orm_obj) -> InterviewResponse:
        return InterviewResponse(
            id=orm_obj.id,
            candidate_id=orm_obj.candidate_id,
            interviewer=orm_obj.interviewer,
            interview_date=orm_obj.interview_date,
            interview_type=orm_obj.interview_type,
            feedback=orm_obj.feedback,
            result=orm_obj.result,
            rejection_reason=orm_obj.rejection_reason,
            rejection_details=orm_obj.rejection_details,
            onboarding_date=orm_obj.onboarding_date,
            approval_status=orm_obj.approval_status,
            hr_name=orm_obj.hr_name,
            hr_approved_by=orm_obj.hr_approved_by,
            hr_approved_at=orm_obj.hr_approved_at.isoformat() if orm_obj.hr_approved_at else None,
            hr_approval_comment=orm_obj.hr_approval_comment,
            interviewer_approved_by=orm_obj.interviewer_approved_by,
            interviewer_approved_at=orm_obj.interviewer_approved_at.isoformat() if orm_obj.interviewer_approved_at else None,
            interviewer_approval_comment=orm_obj.interviewer_approval_comment,
            boss_approved_by=orm_obj.boss_approved_by,
            boss_approved_at=orm_obj.boss_approved_at.isoformat() if orm_obj.boss_approved_at else None,
            boss_approval_comment=orm_obj.boss_approval_comment,
        )

    @staticmethod
    async def get_all():
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(InterviewModel).order_by(desc(InterviewModel.interview_date))
                )
                interviews = result.scalars().all()
                logger.info(f"获取面试列表成功，共{len(interviews)}条")
                return [Interview._orm_to_response(i) for i in interviews]
        except Exception as e:
            logger.error(f"获取面试列表失败: {str(e)}")
            raise Exception(f"获取面试列表失败: {str(e)}")

    @staticmethod
    async def get_by_id(interview_id):
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(InterviewModel).where(InterviewModel.id == interview_id)
                )
                interview = result.scalars().first()
                if not interview:
                    return None
                return Interview._orm_to_response(interview)
        except Exception as e:
            logger.error(f"获取面试ID={interview_id}失败: {str(e)}")
            raise Exception(f"获取面试详情失败: {str(e)}")

    @staticmethod
    async def create(interview: InterviewCreate):
        try:
            async with AsyncSessionLocal() as session:
                orm_obj = InterviewModel(
                    candidate_id=interview.candidate_id,
                    hr_name=interview.hr_name,
                    interviewer=interview.interviewer,
                    interview_date=interview.interview_date,
                    interview_type=interview.interview_type,
                    feedback=interview.feedback,
                    result=interview.result,
                    rejection_reason=interview.rejection_reason,
                    rejection_details=interview.rejection_details,
                    onboarding_date=interview.onboarding_date
                )
                session.add(orm_obj)
                await session.commit()
                await session.refresh(orm_obj)
                logger.info(f"创建面试成功，ID={orm_obj.id}")
                return Interview._orm_to_response(orm_obj)
        except Exception as e:
            logger.error(f"创建面试失败: {str(e)}")
            raise Exception(f"创建面试失败: {str(e)}")

    @staticmethod
    async def update(interview_id, interview: InterviewUpdate):
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(InterviewModel).where(InterviewModel.id == interview_id)
                )
                orm_obj = result.scalars().first()
                if not orm_obj:
                    return None

                field_map = {
                    "interviewer": interview.interviewer,
                    "interview_date": interview.interview_date,
                    "interview_type": interview.interview_type,
                    "feedback": interview.feedback,
                    "result": interview.result,
                    "rejection_reason": interview.rejection_reason,
                    "rejection_details": interview.rejection_details,
                    "onboarding_date": interview.onboarding_date,
                    "approval_status": interview.approval_status,
                    "hr_name": interview.hr_name,
                    "hr_approved_by": interview.hr_approved_by,
                    "hr_approved_at": interview.hr_approved_at,
                    "hr_approval_comment": interview.hr_approval_comment,
                    "interviewer_approved_by": interview.interviewer_approved_by,
                    "interviewer_approved_at": interview.interviewer_approved_at,
                    "interviewer_approval_comment": interview.interviewer_approval_comment,
                    "boss_approved_by": interview.boss_approved_by,
                    "boss_approved_at": interview.boss_approved_at,
                    "boss_approval_comment": interview.boss_approval_comment,
                }

                for field, value in field_map.items():
                    if value is not None:
                        setattr(orm_obj, field, value)

                await session.commit()
                await session.refresh(orm_obj)
                logger.info(f"更新面试成功，ID={interview_id}")
                return Interview._orm_to_response(orm_obj)
        except Exception as e:
            logger.error(f"更新面试失败: {str(e)}")
            raise Exception(f"更新面试失败: {str(e)}")

    @staticmethod
    async def delete(interview_id):
        try:
            async with AsyncSessionLocal() as session:
                await session.execute(sa_delete(InterviewModel).where(InterviewModel.id == interview_id))
                await session.commit()
                logger.info(f"删除面试成功，ID={interview_id}")
                return True
        except Exception as e:
            logger.error(f"删除面试失败: {str(e)}")
            raise Exception(f"删除面试失败: {str(e)}")

    @staticmethod
    async def get_by_candidate_id(candidate_id):
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(InterviewModel).where(InterviewModel.candidate_id == candidate_id)
                )
                interviews = result.scalars().all()
                logger.info(f"获取候选人面试记录成功，候选人ID={candidate_id}，共{len(interviews)}条")
                return [Interview._orm_to_response(i) for i in interviews]
        except Exception as e:
            logger.error(f"获取候选人面试记录失败: {str(e)}")
            raise Exception(f"获取面试记录失败: {str(e)}")

    @staticmethod
    async def get_by_approval_status(status):
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(InterviewModel).where(InterviewModel.approval_status == status)
                    .order_by(desc(InterviewModel.interview_date))
                )
                interviews = result.scalars().all()
                logger.info(f"获取审批状态={status}的面试列表成功，共{len(interviews)}条")
                return [Interview._orm_to_response(i) for i in interviews]
        except Exception as e:
            logger.error(f"获取审批状态面试列表失败: {str(e)}")
            raise Exception(f"获取待审批面试列表失败: {str(e)}")
