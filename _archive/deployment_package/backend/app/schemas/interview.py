from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class InterviewBase(BaseModel):
    candidate_id: int
    hr_name: Optional[str] = None
    interviewer: str
    interview_date: Optional[str] = None
    interview_type: Optional[str] = None
    feedback: Optional[str] = None
    result: Optional[str] = None
    rejection_reason: Optional[str] = None
    rejection_details: Optional[str] = None
    onboarding_date: Optional[str] = None


class InterviewCreate(InterviewBase):
    pass


class InterviewUpdate(BaseModel):
    interviewer: Optional[str] = None
    interview_date: Optional[str] = None
    interview_type: Optional[str] = None
    feedback: Optional[str] = None
    result: Optional[str] = None
    rejection_reason: Optional[str] = None
    rejection_details: Optional[str] = None
    onboarding_date: Optional[str] = None
    approval_status: Optional[str] = None
    hr_name: Optional[str] = None
    hr_approved_by: Optional[str] = None
    hr_approved_at: Optional[str] = None
    hr_approval_comment: Optional[str] = None
    interviewer_approved_by: Optional[str] = None
    interviewer_approved_at: Optional[str] = None
    interviewer_approval_comment: Optional[str] = None
    boss_approved_by: Optional[str] = None
    boss_approved_at: Optional[str] = None
    boss_approval_comment: Optional[str] = None


class InterviewApprovalCreate(BaseModel):
    action: str
    comment: Optional[str] = None


class InterviewResponse(InterviewBase):
    id: int
    approval_status: Optional[str] = None
    hr_name: Optional[str] = None
    hr_approved_by: Optional[str] = None
    hr_approved_at: Optional[datetime] = None
    hr_approval_comment: Optional[str] = None
    interviewer_approved_by: Optional[str] = None
    interviewer_approved_at: Optional[datetime] = None
    interviewer_approval_comment: Optional[str] = None
    boss_approved_by: Optional[str] = None
    boss_approved_at: Optional[datetime] = None
    boss_approval_comment: Optional[str] = None

    class Config:
        from_attributes = True
