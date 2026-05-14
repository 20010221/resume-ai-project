from fastapi import APIRouter, HTTPException, Depends
from typing import List
import logging
from app.models.db_repository import HrInterviewerRepo
from app.models.hr_interviewer import HRInterviewerModel
from app.schemas.hr_interviewer import HRInterviewerCreate, HRInterviewerUpdate, HRInterviewerResponse
from app.middleware.auth_middleware import require_access
from app.database import AsyncSessionLocal
from sqlalchemy import select, update as sa_update, delete as sa_delete

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/interviewers", tags=["interviewers"])


def _to_dict(i: HRInterviewerModel) -> dict:
    return {
        "id": i.id,
        "name": i.name,
        "department": i.department,
        "contact": i.contact,
        "feishu_user_id": i.feishu_user_id,
        "is_active": i.is_active,
        "created_at": i.created_at.isoformat() if i.created_at else None,
        "updated_at": i.updated_at.isoformat() if i.updated_at else None,
    }


@router.get("/", response_model=List[HRInterviewerResponse])
async def list_interviewers(current_user=Depends(require_access(["hr", "director", "boss", "admin"]))):
    interviewers = await HrInterviewerRepo.get_all()
    return [_to_dict(i) for i in interviewers]


@router.get("/active", response_model=List[HRInterviewerResponse])
async def list_active_interviewers(current_user=Depends(require_access(["hr", "director", "boss", "admin"]))):
    all_interviewers = await HrInterviewerRepo.get_all()
    return [_to_dict(i) for i in all_interviewers if i.is_active]


@router.get("/{interviewer_id}", response_model=HRInterviewerResponse)
async def get_interviewer(interviewer_id: int, current_user=Depends(require_access(["hr", "director", "boss", "admin"]))):
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(HRInterviewerModel).where(HRInterviewerModel.id == interviewer_id))
        interviewer = result.scalar_one_or_none()
    if not interviewer:
        raise HTTPException(status_code=404, detail="Interviewer not found")
    return _to_dict(interviewer)


@router.post("/", response_model=HRInterviewerResponse)
async def create_interviewer(request: HRInterviewerCreate, current_user=Depends(require_access(["hr", "director", "boss"]))):
    logger.info(f"创建面试官请求: user={current_user.get('email')}, role={current_user.get('role')}, data={request.dict()}")

    existing = await HrInterviewerRepo.find_by_name(request.name)
    if existing:
        raise HTTPException(status_code=400, detail="Interviewer name already exists")

    data = {
        "name": request.name,
        "department": request.department,
        "contact": request.contact,
        "feishu_user_id": request.feishu_user_id,
        "is_active": True
    }
    interviewer = await HrInterviewerRepo.create(data)
    if not interviewer:
        raise HTTPException(status_code=500, detail=f"Failed to create interviewer. User role: {current_user.get('role')}")
    return _to_dict(interviewer)


@router.put("/{interviewer_id}", response_model=HRInterviewerResponse)
async def update_interviewer(interviewer_id: int, request: HRInterviewerUpdate, current_user=Depends(require_access(["hr", "director", "boss"]))):
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(HRInterviewerModel).where(HRInterviewerModel.id == interviewer_id))
        interviewer = result.scalar_one_or_none()
    if not interviewer:
        raise HTTPException(status_code=404, detail="Interviewer not found")

    if request.name and request.name != interviewer.name:
        existing = await HrInterviewerRepo.find_by_name(request.name)
        if existing:
            raise HTTPException(status_code=400, detail="Interviewer name already exists")

    update_data = {}
    if request.name is not None: update_data["name"] = request.name
    if request.department is not None: update_data["department"] = request.department
    if request.contact is not None: update_data["contact"] = request.contact
    if request.feishu_user_id is not None: update_data["feishu_user_id"] = request.feishu_user_id
    if request.is_active is not None: update_data["is_active"] = request.is_active

    if update_data:
        async with AsyncSessionLocal() as session:
            await session.execute(sa_update(HRInterviewerModel).where(HRInterviewerModel.id == interviewer_id).values(**update_data))
            await session.commit()
            result = await session.execute(select(HRInterviewerModel).where(HRInterviewerModel.id == interviewer_id))
            interviewer = result.scalar_one_or_none()

    return _to_dict(interviewer)


@router.delete("/{interviewer_id}")
async def delete_interviewer(interviewer_id: int, current_user=Depends(require_access(["hr", "director", "boss"]))):
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(HRInterviewerModel).where(HRInterviewerModel.id == interviewer_id))
        interviewer = result.scalar_one_or_none()
    if not interviewer:
        raise HTTPException(status_code=404, detail="Interviewer not found")

    async with AsyncSessionLocal() as session:
        await session.execute(sa_delete(HRInterviewerModel).where(HRInterviewerModel.id == interviewer_id))
        await session.commit()
    return {"message": "Interviewer deleted successfully"}
