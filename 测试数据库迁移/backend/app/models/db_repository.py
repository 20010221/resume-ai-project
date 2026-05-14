import logging
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any
from sqlalchemy import select, desc, func, update, delete, or_, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import Column, Integer, String, Text, BigInteger, DateTime, JSON
from app.database import Base, AsyncSessionLocal
from app.models.candidate import CandidateModel
from app.models.job import JobModel
from app.models.interview import InterviewModel
from app.models.user_role import UserRole
from app.models.job_interviewer import JobInterviewerModel
from app.models.announcement import AnnouncementModel, AnnouncementReadModel
from app.models.talent_pool import TalentPoolModel
from app.models.hr import HRModel
from app.models.hr_interviewer import HRInterviewerModel

logger = logging.getLogger(__name__)


class UploadRecordModel(Base):
    __tablename__ = "upload_records"

    id = Column(Integer, primary_key=True, index=True)
    candidate_id = Column(Integer, nullable=True)
    file_name = Column(Text, nullable=True)
    file_type = Column(Text, nullable=True)
    file_size = Column(BigInteger, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class CandidateRepo:
    @staticmethod
    async def get_all():
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(CandidateModel).order_by(desc(CandidateModel.created_at))
            )
            return result.scalars().all()

    @staticmethod
    async def get_by_id(candidate_id: int):
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(CandidateModel).where(CandidateModel.id == candidate_id)
            )
            return result.scalar_one_or_none()

    @staticmethod
    async def get_by_email(email: str):
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(CandidateModel).where(CandidateModel.email == email)
            )
            return result.scalar_one_or_none()

    @staticmethod
    async def create(data: dict):
        async with AsyncSessionLocal() as session:
            candidate = CandidateModel(**data)
            session.add(candidate)
            await session.commit()
            await session.refresh(candidate)
            return candidate

    @staticmethod
    async def update(candidate_id: int, data: dict):
        async with AsyncSessionLocal() as session:
            if "status_changed_at" not in data:
                data["status_changed_at"] = datetime.now(timezone.utc).isoformat()
            await session.execute(
                update(CandidateModel).where(CandidateModel.id == candidate_id).values(**data)
            )
            await session.commit()
            result = await session.execute(
                select(CandidateModel).where(CandidateModel.id == candidate_id)
            )
            return result.scalar_one_or_none()

    @staticmethod
    async def update_with_optimistic_lock(candidate_id: int, expected_status: str, data: dict):
        async with AsyncSessionLocal() as session:
            data["status_changed_at"] = datetime.now(timezone.utc).isoformat()
            result = await session.execute(
                update(CandidateModel)
                .where(and_(CandidateModel.id == candidate_id, CandidateModel.status == expected_status))
                .values(**data)
            )
            await session.commit()
            return result.rowcount > 0

    @staticmethod
    async def update_status(candidate_id: int, status: str):
        async with AsyncSessionLocal() as session:
            await session.execute(
                update(CandidateModel).where(CandidateModel.id == candidate_id).values(
                    status=status,
                    status_changed_at=datetime.now(timezone.utc).isoformat()
                )
            )
            await session.commit()

    @staticmethod
    async def update_resume_path(candidate_id: int, resume_path: str):
        async with AsyncSessionLocal() as session:
            await session.execute(
                update(CandidateModel).where(CandidateModel.id == candidate_id).values(resume_path=resume_path)
            )
            await session.commit()

    @staticmethod
    async def update_attachments(candidate_id: int, attachments):
        async with AsyncSessionLocal() as session:
            await session.execute(
                update(CandidateModel).where(CandidateModel.id == candidate_id).values(attachments=attachments)
            )
            await session.commit()

    @staticmethod
    async def delete(candidate_id: int):
        async with AsyncSessionLocal() as session:
            await session.execute(delete(InterviewModel).where(InterviewModel.candidate_id == candidate_id))
            result = await session.execute(delete(CandidateModel).where(CandidateModel.id == candidate_id))
            await session.commit()
            return result.rowcount > 0

    @staticmethod
    async def get_stats():
        async with AsyncSessionLocal() as session:
            status_result = await session.execute(select(CandidateModel.status))
            status_counts = {}
            for row in status_result:
                status = row[0]
                status_counts[status] = status_counts.get(status, 0) + 1

            total_result = await session.execute(select(func.count()).select_from(CandidateModel))
            total = total_result.scalar()

            recent_result = await session.execute(
                select(CandidateModel).order_by(desc(CandidateModel.created_at)).limit(5)
            )
            recent = recent_result.scalars().all()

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
                "pending_notify_onboarding": status_counts.get("待通知入职", 0),
                "pending_onboarding": status_counts.get("待入职", 0),
                "onboarded": status_counts.get("已入职", 0),
                "resigned": status_counts.get("已离职", 0),
                "recent_candidates": [
                    {"id": c.id, "name": c.name, "status": c.status, "score": c.score, "created_at": c.created_at.isoformat() if c.created_at else None}
                    for c in recent
                ]
            }

    @staticmethod
    async def get_by_status(status: str):
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(CandidateModel).where(CandidateModel.status == status)
            )
            return result.scalars().all()

    @staticmethod
    async def get_candidates_for_cleanup(cutoff: str):
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(CandidateModel.id, CandidateModel.name, CandidateModel.resume_path)
                .where(and_(CandidateModel.status == "待淘汰", CandidateModel.status_changed_at < cutoff))
            )
            return result.all()


class JobRepo:
    @staticmethod
    async def get_all(search: str = None):
        async with AsyncSessionLocal() as session:
            query = select(JobModel)
            if search:
                query = query.where(
                    or_(
                        JobModel.title.ilike(f"%{search}%"),
                        JobModel.department.ilike(f"%{search}%")
                    )
                )
            result = await query.order_by(desc(JobModel.created_at)).execute() if False else await session.execute(
                query.order_by(desc(JobModel.created_at))
            )
            return result.scalars().all()

    @staticmethod
    async def get_by_id(job_id: int):
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(JobModel).where(JobModel.id == job_id))
            return result.scalar_one_or_none()

    @staticmethod
    async def create(data: dict):
        async with AsyncSessionLocal() as session:
            job = JobModel(**data)
            session.add(job)
            await session.commit()
            await session.refresh(job)
            return job

    @staticmethod
    async def update(job_id: int, data: dict):
        async with AsyncSessionLocal() as session:
            await session.execute(update(JobModel).where(JobModel.id == job_id).values(**data))
            await session.commit()
            result = await session.execute(select(JobModel).where(JobModel.id == job_id))
            return result.scalar_one_or_none()

    @staticmethod
    async def delete(job_id: int):
        async with AsyncSessionLocal() as session:
            await session.execute(delete(JobModel).where(JobModel.id == job_id))
            await session.commit()

    @staticmethod
    async def get_all_job_stats():
        async with AsyncSessionLocal() as session:
            today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
            result = await session.execute(select(CandidateModel.job_id, CandidateModel.created_at))
            stats = {}
            for row in result:
                job_id = row[0]
                if job_id is None:
                    continue
                if job_id not in stats:
                    stats[job_id] = {"today_count": 0, "total_count": 0}
                stats[job_id]["total_count"] += 1
                if row[1] and row[1].isoformat() >= today_start:
                    stats[job_id]["today_count"] += 1
            return stats

    @staticmethod
    async def update_status(job_id: int, status: str):
        async with AsyncSessionLocal() as session:
            await session.execute(update(JobModel).where(JobModel.id == job_id).values(status=status))
            await session.commit()


class InterviewRepo:
    @staticmethod
    async def get_all():
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(InterviewModel).order_by(desc(InterviewModel.interview_date))
            )
            return result.scalars().all()

    @staticmethod
    async def get_by_id(interview_id: int):
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(InterviewModel).where(InterviewModel.id == interview_id))
            return result.scalar_one_or_none()

    @staticmethod
    async def get_by_candidate_id(candidate_id: int):
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(InterviewModel).where(InterviewModel.candidate_id == candidate_id)
            )
            return result.scalars().all()

    @staticmethod
    async def create(data: dict):
        async with AsyncSessionLocal() as session:
            interview = InterviewModel(**data)
            session.add(interview)
            await session.commit()
            await session.refresh(interview)
            return interview

    @staticmethod
    async def update(interview_id: int, data: dict):
        async with AsyncSessionLocal() as session:
            await session.execute(update(InterviewModel).where(InterviewModel.id == interview_id).values(**data))
            await session.commit()
            result = await session.execute(select(InterviewModel).where(InterviewModel.id == interview_id))
            return result.scalar_one_or_none()

    @staticmethod
    async def delete(interview_id: int):
        async with AsyncSessionLocal() as session:
            await session.execute(delete(InterviewModel).where(InterviewModel.id == interview_id))
            await session.commit()

    @staticmethod
    async def delete_by_candidate_id(candidate_id: int):
        async with AsyncSessionLocal() as session:
            await session.execute(delete(InterviewModel).where(InterviewModel.candidate_id == candidate_id))
            await session.commit()

    @staticmethod
    async def get_by_approval_status(status: str):
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(InterviewModel).where(InterviewModel.approval_status == status)
                .order_by(desc(InterviewModel.interview_date))
            )
            return result.scalars().all()

    @staticmethod
    async def get_with_reminders():
        async with AsyncSessionLocal() as session:
            now = datetime.now(timezone.utc).isoformat()
            result = await session.execute(
                select(InterviewModel).where(
                    and_(InterviewModel.reminder_enabled == True, InterviewModel.reminder_date <= now)
                )
            )
            return result.scalars().all()

    @staticmethod
    async def update_card_message_id(interview_id: int, field: str, message_id: str):
        async with AsyncSessionLocal() as session:
            await session.execute(
                update(InterviewModel).where(InterviewModel.id == interview_id).values(**{field: message_id})
            )
            await session.commit()


class UserRoleRepo:
    @staticmethod
    async def get_by_username(username: str):
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(UserRole).where(UserRole.username == username))
            return result.scalar_one_or_none()

    @staticmethod
    async def get_by_user_id(user_id: str):
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(UserRole).where(UserRole.user_id == user_id))
            return result.scalar_one_or_none()

    @staticmethod
    async def get_by_display_name(display_name: str):
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(UserRole).where(UserRole.display_name == display_name))
            return result.scalar_one_or_none()

    @staticmethod
    async def get_by_role(role: str):
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(UserRole).where(UserRole.role == role))
            return result.scalars().all()

    @staticmethod
    async def get_all():
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(UserRole))
            return result.scalars().all()

    @staticmethod
    async def create(data: dict):
        async with AsyncSessionLocal() as session:
            user = UserRole(**data)
            session.add(user)
            await session.commit()
            await session.refresh(user)
            return user

    @staticmethod
    async def update(user_id_or_id, data: dict, by_field="id"):
        async with AsyncSessionLocal() as session:
            if by_field == "user_id":
                await session.execute(update(UserRole).where(UserRole.user_id == user_id_or_id).values(**data))
            else:
                await session.execute(update(UserRole).where(UserRole.id == user_id_or_id).values(**data))
            await session.commit()

    @staticmethod
    async def delete(user_id_or_id: int, by_field="id"):
        async with AsyncSessionLocal() as session:
            if by_field == "user_id":
                await session.execute(delete(UserRole).where(UserRole.user_id == user_id_or_id))
            else:
                await session.execute(delete(UserRole).where(UserRole.id == user_id_or_id))
            await session.commit()

    @staticmethod
    async def get_feishu_user_id_by_name(name: str):
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(UserRole.feishu_user_id).where(UserRole.display_name == name)
            )
            row = result.first()
            return row[0] if row else None

    @staticmethod
    async def get_feishu_open_id_by_name(name: str):
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(UserRole.feishu_open_id).where(UserRole.display_name == name)
            )
            row = result.first()
            return row[0] if row else None

    @staticmethod
    async def get_feishu_open_id_by_role(role: str):
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(UserRole.feishu_open_id).where(UserRole.role == role).limit(1)
            )
            row = result.first()
            return row[0] if row else None


class JobInterviewerRepo:
    @staticmethod
    async def get_by_job_id(job_id: int):
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(JobInterviewerModel).where(JobInterviewerModel.job_id == job_id)
                .order_by(JobInterviewerModel.interviewer_type, JobInterviewerModel.interviewer_name)
            )
            return result.scalars().all()

    @staticmethod
    async def get_all():
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(JobInterviewerModel).order_by(desc(JobInterviewerModel.job_id), JobInterviewerModel.interviewer_type, JobInterviewerModel.interviewer_name)
            )
            return result.scalars().all()

    @staticmethod
    async def get_by_id(interviewer_id: int):
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(JobInterviewerModel).where(JobInterviewerModel.id == interviewer_id))
            return result.scalar_one_or_none()

    @staticmethod
    async def create(data: dict):
        async with AsyncSessionLocal() as session:
            item = JobInterviewerModel(**data)
            session.add(item)
            await session.commit()
            await session.refresh(item)
            return item

    @staticmethod
    async def update(interviewer_id: int, data: dict):
        async with AsyncSessionLocal() as session:
            await session.execute(update(JobInterviewerModel).where(JobInterviewerModel.id == interviewer_id).values(**data))
            await session.commit()
            result = await session.execute(select(JobInterviewerModel).where(JobInterviewerModel.id == interviewer_id))
            return result.scalar_one_or_none()

    @staticmethod
    async def delete(interviewer_id: int):
        async with AsyncSessionLocal() as session:
            await session.execute(delete(JobInterviewerModel).where(JobInterviewerModel.id == interviewer_id))
            await session.commit()

    @staticmethod
    async def delete_by_name(name: str):
        async with AsyncSessionLocal() as session:
            await session.execute(delete(JobInterviewerModel).where(JobInterviewerModel.interviewer_name == name))
            await session.commit()

    @staticmethod
    async def get_by_name(name: str):
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(JobInterviewerModel).where(JobInterviewerModel.interviewer_name == name)
                .order_by(desc(JobInterviewerModel.job_id), JobInterviewerModel.interviewer_type)
            )
            return result.scalars().all()

    @staticmethod
    async def get_all_names():
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(JobInterviewerModel.interviewer_name))
            return [row[0] for row in result]

    @staticmethod
    async def find_existing(job_id: Optional[int], interviewer_name: str, interviewer_type: str):
        async with AsyncSessionLocal() as session:
            if job_id is None:
                result = await session.execute(
                    select(JobInterviewerModel).where(
                        and_(JobInterviewerModel.job_id.is_(None), JobInterviewerModel.interviewer_name == interviewer_name, JobInterviewerModel.interviewer_type == interviewer_type)
                    )
                )
            else:
                result = await session.execute(
                    select(JobInterviewerModel).where(
                        and_(JobInterviewerModel.job_id == job_id, JobInterviewerModel.interviewer_name == interviewer_name, JobInterviewerModel.interviewer_type == interviewer_type)
                    )
                )
            return result.scalars().all()

    @staticmethod
    async def get_first_interviewer_by_job(job_id: int, interviewer_type: str = None):
        async with AsyncSessionLocal() as session:
            query = select(JobInterviewerModel.interviewer_name).where(JobInterviewerModel.job_id == job_id)
            if interviewer_type:
                query = query.where(JobInterviewerModel.interviewer_type == interviewer_type)
            query = query.limit(1)
            result = await session.execute(query)
            row = result.first()
            return row[0] if row else None

    @staticmethod
    async def get_by_job_and_type(job_id: int, interviewer_type: str):
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(JobInterviewerModel).where(
                    and_(JobInterviewerModel.job_id == job_id, JobInterviewerModel.interviewer_type == interviewer_type)
                ).order_by(JobInterviewerModel.interviewer_name)
            )
            return result.scalars().all()

    @staticmethod
    async def get_unassigned_by_name(name: str, interviewer_type: str):
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(JobInterviewerModel).where(
                    and_(JobInterviewerModel.job_id.is_(None), JobInterviewerModel.interviewer_name == name, JobInterviewerModel.interviewer_type == interviewer_type)
                )
            )
            return result.scalars().all()


class AnnouncementRepo:
    @staticmethod
    async def get_all():
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(AnnouncementModel).order_by(desc(AnnouncementModel.publish_time))
            )
            return result.scalars().all()

    @staticmethod
    async def get_by_id(announcement_id: int):
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(AnnouncementModel).where(AnnouncementModel.id == announcement_id))
            return result.scalar_one_or_none()

    @staticmethod
    async def create(data: dict):
        async with AsyncSessionLocal() as session:
            item = AnnouncementModel(**data)
            session.add(item)
            await session.commit()
            await session.refresh(item)
            return item

    @staticmethod
    async def update(announcement_id: int, data: dict):
        async with AsyncSessionLocal() as session:
            await session.execute(update(AnnouncementModel).where(AnnouncementModel.id == announcement_id).values(**data))
            await session.commit()
            result = await session.execute(select(AnnouncementModel).where(AnnouncementModel.id == announcement_id))
            return result.scalar_one_or_none()

    @staticmethod
    async def get_active():
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(AnnouncementModel).where(AnnouncementModel.is_active == True)
                .order_by(desc(AnnouncementModel.publish_time))
            )
            return result.scalars().all()

    @staticmethod
    async def mark_read(announcement_id: int, user_id: str):
        async with AsyncSessionLocal() as session:
            existing = await session.execute(
                select(AnnouncementReadModel).where(
                    and_(AnnouncementReadModel.announcement_id == announcement_id, AnnouncementReadModel.user_id == user_id)
                )
            )
            if not existing.scalar_one_or_none():
                read = AnnouncementReadModel(announcement_id=announcement_id, user_id=user_id)
                session.add(read)
                await session.commit()

    @staticmethod
    async def get_read_ids(user_id: str):
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(AnnouncementReadModel.announcement_id).where(AnnouncementReadModel.user_id == user_id)
            )
            return [row[0] for row in result]

    @staticmethod
    async def get_reads_by_ids(announcement_ids: list, user_id: str):
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(AnnouncementReadModel.announcement_id, AnnouncementReadModel.read_at)
                .where(and_(AnnouncementReadModel.user_id == user_id, AnnouncementReadModel.announcement_id.in_(announcement_ids)))
            )
            return result.all()


class TalentPoolRepo:
    @staticmethod
    async def get_all():
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(TalentPoolModel).order_by(desc(TalentPoolModel.created_at))
            )
            return result.scalars().all()

    @staticmethod
    async def get_by_id(talent_id: int):
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(TalentPoolModel).where(TalentPoolModel.id == talent_id))
            return result.scalar_one_or_none()

    @staticmethod
    async def create(data: dict):
        async with AsyncSessionLocal() as session:
            item = TalentPoolModel(**data)
            session.add(item)
            await session.commit()
            await session.refresh(item)
            return item

    @staticmethod
    async def update(talent_id: int, data: dict):
        async with AsyncSessionLocal() as session:
            await session.execute(update(TalentPoolModel).where(TalentPoolModel.id == talent_id).values(**data))
            await session.commit()
            result = await session.execute(select(TalentPoolModel).where(TalentPoolModel.id == talent_id))
            return result.scalar_one_or_none()

    @staticmethod
    async def delete(talent_id: int):
        async with AsyncSessionLocal() as session:
            await session.execute(delete(TalentPoolModel).where(TalentPoolModel.id == talent_id))
            await session.commit()

    @staticmethod
    async def check_duplicate(source_candidate_id: int, status: str = "active"):
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(TalentPoolModel.id).where(
                    and_(TalentPoolModel.source_candidate_id == source_candidate_id, TalentPoolModel.status == status)
                )
            )
            return result.first() is not None

    @staticmethod
    async def get_stats():
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(TalentPoolModel.category, TalentPoolModel.status))
            stats = {}
            for row in result:
                key = f"{row[0]}_{row[1]}"
                stats[key] = stats.get(key, 0) + 1
            return stats


class HrRepo:
    @staticmethod
    async def get_all():
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(HRModel))
            return result.scalars().all()

    @staticmethod
    async def check_exists():
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(HRModel.id).limit(1))
            return result.first() is not None


class HrInterviewerRepo:
    @staticmethod
    async def get_all():
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(HRInterviewerModel))
            return result.scalars().all()

    @staticmethod
    async def get_count():
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(func.count()).select_from(HRInterviewerModel))
            return result.scalar()

    @staticmethod
    async def find_by_name(name: str):
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(HRInterviewerModel).where(HRInterviewerModel.name == name))
            return result.scalars().all()

    @staticmethod
    async def create(data: dict):
        async with AsyncSessionLocal() as session:
            item = HRInterviewerModel(**data)
            session.add(item)
            await session.commit()
            await session.refresh(item)
            return item

    @staticmethod
    async def delete_by_name(name: str):
        async with AsyncSessionLocal() as session:
            await session.execute(delete(HRInterviewerModel).where(HRInterviewerModel.name == name))
            await session.commit()


class UploadRecordRepo:
    @staticmethod
    async def create(data: dict):
        async with AsyncSessionLocal() as session:
            record = UploadRecordModel(**data)
            session.add(record)
            await session.commit()
            await session.refresh(record)
            return record

    @staticmethod
    async def get_today(today_start: str):
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(UploadRecordModel, func.count().over().label('total'))
                .where(UploadRecordModel.created_at >= today_start)
                .order_by(desc(UploadRecordModel.created_at))
            )
            return result.all()

    @staticmethod
    async def cleanup_old(cutoff: str):
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(UploadRecordModel.id).where(UploadRecordModel.created_at < cutoff)
            )
            ids = [row[0] for row in result]
            if ids:
                await session.execute(delete(UploadRecordModel).where(UploadRecordModel.id.in_(ids)))
                await session.commit()
            return len(ids)

    @staticmethod
    async def delete_all():
        async with AsyncSessionLocal() as session:
            await session.execute(delete(UploadRecordModel).where(UploadRecordModel.id != 0))
            await session.commit()
