from sqlalchemy import Column, Integer, String, Text, DateTime, func
from app.database import Base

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
