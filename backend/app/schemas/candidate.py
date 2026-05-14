from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List

class CandidateBase(BaseModel):
    name: str
    email: str
    phone: Optional[str] = None
    status: Optional[str] = "待筛选"
    read_status: Optional[str] = "未读"
    job_category: Optional[str] = None
    job_id: Optional[int] = None
    resume_path: Optional[str] = None
    education: Optional[str] = None
    major: Optional[str] = None
    work_years: Optional[str] = None
    skills: Optional[str] = None
    processing_status: Optional[str] = "pending"
    hr_name: Optional[str] = None
    file_hash: Optional[str] = None
    hire_date: Optional[datetime] = None
    onboard_date: Optional[datetime] = None
    hire_notes: Optional[str] = None
    source_talent_id: Optional[int] = None

class CandidateCreate(CandidateBase):
    pass

class CandidateUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    status: Optional[str] = None
    read_status: Optional[str] = None
    score: Optional[int] = None
    job_category: Optional[str] = None
    job_id: Optional[int] = None
    resume_path: Optional[str] = None
    education: Optional[str] = None
    major: Optional[str] = None
    work_years: Optional[str] = None
    skills: Optional[str] = None
    score_reason: Optional[str] = None
    score_highlights: Optional[str] = None
    score_concerns: Optional[str] = None
    recommendation: Optional[str] = None
    processing_status: Optional[str] = None
    hr_name: Optional[str] = None
    hire_date: Optional[datetime] = None
    onboard_date: Optional[datetime] = None
    hire_notes: Optional[str] = None
    source_talent_id: Optional[int] = None

class CandidateResponse(CandidateBase):
    id: int
    resume_path: Optional[str] = None
    score: Optional[int] = None
    score_reason: Optional[str] = None
    score_highlights: Optional[str] = None
    score_concerns: Optional[str] = None
    recommendation: Optional[str] = None
    created_at: datetime
    attachments: Optional[List[dict]] = None
    file_hash: Optional[str] = None
    hire_date: Optional[datetime] = None
    onboard_date: Optional[datetime] = None
    hire_notes: Optional[str] = None
    source_talent_id: Optional[int] = None

    class Config:
        from_attributes = True
