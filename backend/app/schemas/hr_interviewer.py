from pydantic import BaseModel
from typing import Optional


class HRInterviewerBase(BaseModel):
    name: str
    department: Optional[str] = None
    contact: Optional[str] = None
    feishu_user_id: Optional[str] = None


class HRInterviewerCreate(HRInterviewerBase):
    pass


class HRInterviewerUpdate(BaseModel):
    name: Optional[str] = None
    department: Optional[str] = None
    contact: Optional[str] = None
    feishu_user_id: Optional[str] = None
    is_active: Optional[bool] = None


class HRInterviewerResponse(HRInterviewerBase):
    id: int
    is_active: bool = True
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    class Config:
        from_attributes = True
