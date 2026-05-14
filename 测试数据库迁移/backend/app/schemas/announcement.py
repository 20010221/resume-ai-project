from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class AnnouncementBase(BaseModel):
    title: str
    content: Optional[str] = None
    target_roles: Optional[List[str]] = []
    publish_time: Optional[datetime] = None


class AnnouncementCreate(AnnouncementBase):
    pass


class AnnouncementUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    target_roles: Optional[List[str]] = None
    publish_time: Optional[datetime] = None
    is_active: Optional[bool] = None


class AnnouncementResponse(AnnouncementBase):
    id: int
    is_active: bool
    created_by: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    is_read: Optional[bool] = None
    read_at: Optional[datetime] = None

    class Config:
        from_attributes = True
