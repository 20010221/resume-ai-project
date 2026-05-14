from pydantic import BaseModel
from typing import Optional

class JobInterviewerCreate(BaseModel):
    job_id: int
    interviewer_name: str
    is_default: bool = False
    feishu_user_id: Optional[str] = None

class JobInterviewerUpdate(BaseModel):
    interviewer_name: Optional[str] = None
    is_default: Optional[bool] = None
    feishu_user_id: Optional[str] = None

class JobInterviewerResponse(BaseModel):
    id: int
    job_id: int
    interviewer_name: str
    is_default: bool
    feishu_user_id: Optional[str] = None
    created_at: Optional[str] = None

    class Config:
        from_attributes = True
