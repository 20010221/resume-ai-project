from sqlalchemy import Column, Integer, String, Float, Text, DateTime, func
from app.database import Base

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
