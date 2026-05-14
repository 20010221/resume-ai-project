from sqlalchemy import Column, Integer, String, Text, DateTime, func
from app.database import Base

class JobModel(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    salary_range = Column(String, default="")
    description = Column(Text, nullable=True)
    requirements = Column(Text, nullable=True)
    department = Column(String, default="")
    job_category = Column(String, default="")
    experience = Column(String, default="")
    education = Column(String, default="")
    status = Column(String, default="online")
    interview_rounds = Column(String, default="initial_and_retest")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
