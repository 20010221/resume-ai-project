from pydantic import BaseModel
from typing import Optional


class HRBase(BaseModel):
    hr_name: str
    feishu_user_id: Optional[str] = None


class HRCreate(HRBase):
    pass


class HRUpdate(BaseModel):
    hr_name: Optional[str] = None
    feishu_user_id: Optional[str] = None


class HRResponse(HRBase):
    id: int
    created_at: Optional[str] = None

    class Config:
        from_attributes = True
