from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List


class InterviewBase(BaseModel):
    candidate_id: int
    hr_name: Optional[str] = None
    interviewer: Optional[str] = None
    interviewers: Optional[List[str]] = None
    interview_date: Optional[str] = None
    interview_type: Optional[str] = '初试'
    interview_format: Optional[str] = '线下'
    meeting_link: Optional[str] = None
    cancel_reason: Optional[str] = None
    confirmation_status: Optional[str] = '待确认'
    feedback: Optional[str] = None
    result: Optional[str] = None
    rejection_reason: Optional[str] = None
    rejection_details: Optional[str] = None
    onboarding_date: Optional[str] = None
    interview_round: Optional[str] = '初试'
    retest_status: Optional[str] = None
    interview_status: Optional[str] = '待安排'
    reminder_enabled: Optional[bool] = False
    reminder_date: Optional[str] = None
    status_note: Optional[str] = None
    available_time_note: Optional[str] = None


class InterviewCreate(InterviewBase):
    pass


class InterviewUpdate(BaseModel):
    interviewer: Optional[str] = None
    interviewers: Optional[List[str]] = None
    interview_date: Optional[str] = None
    interview_type: Optional[str] = None
    interview_format: Optional[str] = None
    meeting_link: Optional[str] = None
    cancel_reason: Optional[str] = None
    confirmation_status: Optional[str] = None
    feedback: Optional[str] = None
    result: Optional[str] = None
    rejection_reason: Optional[str] = None
    rejection_details: Optional[str] = None
    onboarding_date: Optional[str] = None
    interview_round: Optional[str] = None
    retest_status: Optional[str] = None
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
    interview_status: Optional[str] = None
    reminder_enabled: Optional[bool] = None
    reminder_date: Optional[str] = None
    status_note: Optional[str] = None
    available_time_note: Optional[str] = None


class InterviewApprovalCreate(BaseModel):
    action: str
    hr_comment: Optional[str] = None
    interviewer_comment: Optional[str] = None


class WithdrawRequest(BaseModel):
    cancel_reason: Optional[str] = None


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
    salary_range: Optional[str] = None
    interviewers: Optional[List[str]] = None
    interview_status: Optional[str] = '待安排'
    reminder_enabled: Optional[bool] = False
    reminder_date: Optional[datetime] = None
    status_note: Optional[str] = None
    available_time_note: Optional[str] = None
    interview_round: Optional[str] = '初试'
    retest_status: Optional[str] = None

    class Config:
        from_attributes = True
