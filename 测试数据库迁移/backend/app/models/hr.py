from sqlalchemy import Column, Integer, String, DateTime, func
from app.database import Base

class HRModel(Base):
    __tablename__ = "hrs"

    id = Column(Integer, primary_key=True, index=True)
    hr_name = Column(String, nullable=False)
    feishu_user_id = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
