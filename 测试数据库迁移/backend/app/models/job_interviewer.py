from sqlalchemy import Column, Integer, String, Boolean, DateTime, func
from app.database import Base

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
