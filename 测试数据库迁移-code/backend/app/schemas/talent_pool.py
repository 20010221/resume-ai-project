from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List


class TalentPoolBase(BaseModel):
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    category: Optional[str] = "hiring_reserve"
    status: Optional[str] = "active"
    job_id: Optional[int] = None
    skills: Optional[str] = None
    score: Optional[int] = None
    source_candidate_id: Optional[int] = None
    notes: Optional[str] = None
    blacklist_reason: Optional[str] = None
    interview_feedback: Optional[str] = None
    hr_approval_comment: Optional[str] = None
    interviewer_approval_comment: Optional[str] = None
    boss_approval_comment: Optional[str] = None
    hired_at: Optional[datetime] = None


class TalentPoolCreate(TalentPoolBase):
    pass


class TalentPoolUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    category: Optional[str] = None
    status: Optional[str] = None
    job_id: Optional[int] = None
    skills: Optional[str] = None
    score: Optional[int] = None
    notes: Optional[str] = None
    blacklist_reason: Optional[str] = None
    hired_at: Optional[datetime] = None


class TalentPoolResponse(TalentPoolBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
