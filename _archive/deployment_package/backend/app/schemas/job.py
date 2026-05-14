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

class JobCreate(JobBase):
    pass

class JobUpdate(JobBase):
    pass

class Job(JobBase):
    id: int
    created_at: datetime
    
    class Config:
        from_attributes = True
