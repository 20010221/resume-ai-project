from pydantic import BaseModel
from typing import Optional, List

class JobInterviewerCreate(BaseModel):
    job_ids: Optional[List[int]] = None
    interviewer_name: str
    interviewer_types: List[str] = ["初试面试官"]
    feishu_user_id: Optional[str] = None
    department: Optional[str] = None
    contact: Optional[str] = None

class JobInterviewerUpdate(BaseModel):
    job_id: Optional[int] = None
    interviewer_name: Optional[str] = None
    interviewer_type: Optional[str] = None
    feishu_user_id: Optional[str] = None
    department: Optional[str] = None
    contact: Optional[str] = None

class JobInterviewerBatchUpdate(BaseModel):
    interviewer_name: str
    job_ids: Optional[List[int]] = None
    interviewer_types: List[str] = ["初试面试官"]
    department: Optional[str] = None
    contact: Optional[str] = None

class JobInterviewerResponse(BaseModel):
    id: int
    job_id: Optional[int] = None
    interviewer_name: str
    interviewer_type: str = "初试面试官"
    is_default: bool = False
    feishu_user_id: Optional[str] = None
    department: Optional[str] = None
    contact: Optional[str] = None
    created_at: Optional[str] = None

    class Config:
        from_attributes = True
