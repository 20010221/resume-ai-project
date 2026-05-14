import logging
from sqlalchemy import select, delete as sa_delete, func, desc
from sqlalchemy import Column, Integer, String, DateTime
from app.database import AsyncSessionLocal, Base
from datetime import datetime

logger = logging.getLogger(__name__)

class UploadRecordModel(Base):
    __tablename__ = "upload_records"

    id = Column(Integer, primary_key=True, index=True)
    candidate_id = Column(Integer, nullable=True)
    candidate_name = Column(String, nullable=True)
    job_title = Column(String, nullable=True)
    file_name = Column(String, nullable=True)
    file_type = Column(String, nullable=True)
    file_size = Column(Integer, nullable=True)
    attachment_index = Column(Integer, nullable=True)
    uploaded_by = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class UploadRecord:
    @staticmethod
    async def create(candidate_id, candidate_name, job_title, file_name, file_type, file_size, attachment_index, uploaded_by):
        try:
            async with AsyncSessionLocal() as session:
                orm_obj = UploadRecordModel(
                    candidate_id=candidate_id,
                    candidate_name=candidate_name,
                    job_title=job_title,
                    file_name=file_name,
                    file_type=file_type,
                    file_size=file_size,
                    attachment_index=attachment_index,
                    uploaded_by=uploaded_by
                )
                session.add(orm_obj)
                await session.commit()
                await session.refresh(orm_obj)
                return {
                    "id": orm_obj.id,
                    "candidate_id": orm_obj.candidate_id,
                    "candidate_name": orm_obj.candidate_name,
                    "job_title": orm_obj.job_title,
                    "file_name": orm_obj.file_name,
                    "file_type": orm_obj.file_type,
                    "file_size": orm_obj.file_size,
                    "attachment_index": orm_obj.attachment_index,
                    "uploaded_by": orm_obj.uploaded_by,
                    "created_at": orm_obj.created_at.isoformat() if orm_obj.created_at else None
                }
        except Exception as e:
            logger.error(f"创建上传记录失败: {str(e)}")
            return None

    @staticmethod
    async def get_today_records(page=1, page_size=10):
        try:
            async with AsyncSessionLocal() as session:
                today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
                count_result = await session.execute(
                    select(func.count(UploadRecordModel.id)).where(UploadRecordModel.created_at >= today_start)
                )
                total = count_result.scalar()
                query = select(UploadRecordModel).where(UploadRecordModel.created_at >= today_start).order_by(desc(UploadRecordModel.created_at))
                start = (page - 1) * page_size
                query = query.offset(start).limit(page_size)
                result = await session.execute(query)
                records = []
                for r in result.scalars().all():
                    records.append({
                        "id": r.id,
                        "candidate_id": r.candidate_id,
                        "candidate_name": r.candidate_name,
                        "job_title": r.job_title,
                        "file_name": r.file_name,
                        "file_type": r.file_type,
                        "file_size": r.file_size,
                        "attachment_index": r.attachment_index,
                        "uploaded_by": r.uploaded_by,
                        "created_at": r.created_at.isoformat() if r.created_at else None
                    })
                return {"items": records, "total": total, "page": page, "page_size": page_size}
        except Exception as e:
            logger.error(f"获取上传记录失败: {str(e)}")
            raise Exception(f"获取上传记录失败: {str(e)}")

    @staticmethod
    async def clear_all():
        try:
            async with AsyncSessionLocal() as session:
                await session.execute(sa_delete(UploadRecordModel).where(UploadRecordModel.id > 0))
                await session.commit()
                logger.info("清除所有上传记录成功")
                return True
        except Exception as e:
            logger.error(f"清除上传记录失败: {str(e)}")
            raise Exception(f"清除上传记录失败: {str(e)}")
