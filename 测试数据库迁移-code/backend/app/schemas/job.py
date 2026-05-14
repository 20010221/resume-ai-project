from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class JobBase(BaseModel):
    title: str = Field(..., description="职位标题")
    salary_range: Optional[str] = Field(default="", description="薪资范围")
    description: str = Field(..., description="职位描述")
    requirements: str = Field(..., description="职位要求")
    department: str = Field(..., description="部门")
    job_category: Optional[str] = Field(default="", description="岗位类别")
    experience: str = Field(..., description="工作经验要求")
    education: str = Field(..., description="教育背景要求")
    status: Optional[str] = Field(default="online", description="岗位状态 online/offline")
    interview_rounds: Optional[str] = Field(default="initial_and_retest", description="面试轮次配置: only_initial=仅初试, initial_and_retest=初试+复试")

class JobCreate(JobBase):
    pass

class JobUpdate(BaseModel):
    title: Optional[str] = None
    salary_range: Optional[str] = None
    description: Optional[str] = None
    requirements: Optional[str] = None
    department: Optional[str] = None
    job_category: Optional[str] = None
    experience: Optional[str] = None
    education: Optional[str] = None
    status: Optional[str] = None
    interview_rounds: Optional[str] = None

class Job(JobBase):
    id: int
    created_at: datetime
    today_count: int = 0
    total_count: int = 0

    class Config:
        from_attributes = True
