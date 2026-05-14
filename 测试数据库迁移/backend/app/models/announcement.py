from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, JSON, func
from app.database import Base

class AnnouncementModel(Base):
    __tablename__ = "announcements"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    content = Column(Text, nullable=True)
    target_roles = Column(JSON, default=list)
    publish_time = Column(DateTime(timezone=True), nullable=True)
    is_active = Column(Boolean, default=True)
    created_by = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=True)

class AnnouncementReadModel(Base):
    __tablename__ = "announcement_reads"

    id = Column(Integer, primary_key=True, index=True)
    announcement_id = Column(Integer, nullable=False, index=True)
    user_id = Column(String, nullable=False, index=True)
    read_at = Column(DateTime(timezone=True), server_default=func.now())
