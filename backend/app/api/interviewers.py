from fastapi import APIRouter, HTTPException, Depends
from typing import List
import logging
from app.models.hr_interviewer import HRInterviewer
from app.schemas.hr_interviewer import HRInterviewerCreate, HRInterviewerUpdate, HRInterviewerResponse
from app.middleware.auth_middleware import require_access

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/interviewers", tags=["interviewers"])


@router.get("/", response_model=List[HRInterviewerResponse])
async def list_interviewers(current_user=Depends(require_access(["hr", "director", "boss", "admin"]))):
    interviewers = HRInterviewer.get_all()
    return [interviewer.to_dict() for interviewer in interviewers]


@router.get("/active", response_model=List[HRInterviewerResponse])
async def list_active_interviewers(current_user=Depends(require_access(["hr", "director", "boss", "admin"]))):
    return [interviewer.to_dict() for interviewer in HRInterviewer.get_active_interviewers()]


@router.get("/{interviewer_id}", response_model=HRInterviewerResponse)
async def get_interviewer(interviewer_id: int, current_user=Depends(require_access(["hr", "director", "boss", "admin"]))):
    interviewer = HRInterviewer.get_by_id(interviewer_id)
    if not interviewer:
        raise HTTPException(status_code=404, detail="Interviewer not found")
    return interviewer.to_dict()


@router.post("/", response_model=HRInterviewerResponse)
async def create_interviewer(request: HRInterviewerCreate, current_user=Depends(require_access(["hr", "director", "boss"]))):
    logger.info(f"创建面试官请求: user={current_user.get('email')}, role={current_user.get('role')}, data={request.dict()}")

    existing = HRInterviewer.get_by_name(request.name)
    if existing:
        raise HTTPException(status_code=400, detail="Interviewer name already exists")

    interviewer = HRInterviewer.create(request.name, request.department, request.contact, request.feishu_user_id)
    if not interviewer:
        raise HTTPException(status_code=500, detail=f"Failed to create interviewer. Check backend logs for details. User role: {current_user.get('role')}")
    return interviewer.to_dict()


@router.put("/{interviewer_id}", response_model=HRInterviewerResponse)
async def update_interviewer(interviewer_id: int, request: HRInterviewerUpdate, current_user=Depends(require_access(["hr", "director", "boss"]))):
    interviewer = HRInterviewer.get_by_id(interviewer_id)
    if not interviewer:
        raise HTTPException(status_code=404, detail="Interviewer not found")

    if request.name and request.name != interviewer.name:
        existing = HRInterviewer.get_by_name(request.name)
        if existing:
            raise HTTPException(status_code=400, detail="Interviewer name already exists")

    updated_interviewer = HRInterviewer.update(
        interviewer_id, request.name, request.department, request.contact, request.feishu_user_id, request.is_active
    )
    if not updated_interviewer:
        raise HTTPException(status_code=500, detail="Failed to update interviewer")
    return updated_interviewer.to_dict()


@router.delete("/{interviewer_id}")
async def delete_interviewer(interviewer_id: int, current_user=Depends(require_access(["hr", "director", "boss"]))):
    interviewer = HRInterviewer.get_by_id(interviewer_id)
    if not interviewer:
        raise HTTPException(status_code=404, detail="Interviewer not found")

    success = HRInterviewer.delete(interviewer_id)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to delete interviewer")
    return {"message": "Interviewer deleted successfully"}
