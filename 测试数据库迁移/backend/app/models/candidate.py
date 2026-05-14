from sqlalchemy import Column, Integer, String, Float, Text, DateTime, JSON, func
from app.database import Base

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
    attachments = Column(JSON, nullable=True)
