from sqlalchemy import Column, Integer, String, Boolean, DateTime, func
from app.database import Base

class HRInterviewerModel(Base):
    __tablename__ = "hr_interviewers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    department = Column(String, nullable=True)
    contact = Column(String, nullable=True)
    feishu_user_id = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=True)
