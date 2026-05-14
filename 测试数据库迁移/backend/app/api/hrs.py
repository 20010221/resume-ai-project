from fastapi import APIRouter, HTTPException, Depends
from typing import List
from app.models.db_repository import HrRepo
from app.models.hr import HRModel
from app.schemas.hr import HRCreate, HRUpdate, HRResponse
from app.middleware.auth_middleware import require_access
from sqlalchemy import select

router = APIRouter(prefix="/hrs", tags=["hrs"])


def _hr_to_dict(h: HRModel) -> dict:
    return {
        "id": h.id,
        "hr_name": h.hr_name,
        "feishu_user_id": h.feishu_user_id,
        "created_at": h.created_at.isoformat() if h.created_at else None,
    }


@router.get("/", response_model=List[HRResponse])
async def list_hrs(current_user=Depends(require_access(["hr", "director", "boss", "admin"]))):
    hrs = await HrRepo.get_all()
    return [_hr_to_dict(h) for h in hrs]


@router.get("/names", response_model=List[str])
async def list_hr_names(current_user=Depends(require_access(["hr", "director", "boss", "admin"]))):
    hrs = await HrRepo.get_all()
    return [h.hr_name for h in hrs]


@router.get("/{hr_id}", response_model=HRResponse)
async def get_hr(hr_id: int, current_user=Depends(require_access(["hr", "director", "boss", "admin"]))):
    from app.database import AsyncSessionLocal
    async with AsyncSessionLocal() as session:
        from sqlalchemy import select
        result = await session.execute(select(HRModel).where(HRModel.id == hr_id))
        hr = result.scalar_one_or_none()
    if not hr:
        raise HTTPException(status_code=404, detail="HR not found")
    return _hr_to_dict(hr)


@router.post("/", response_model=HRResponse)
async def create_hr(request: HRCreate, current_user=Depends(require_access(["hr", "director", "boss", "admin"]))):
    from app.database import AsyncSessionLocal
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(HRModel).where(HRModel.hr_name == request.hr_name))
        existing = result.scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=400, detail="HR name already exists")

    from app.database import AsyncSessionLocal
    async with AsyncSessionLocal() as session:
        hr = HRModel(hr_name=request.hr_name, feishu_user_id=request.feishu_user_id)
        session.add(hr)
        await session.commit()
        await session.refresh(hr)
    return _hr_to_dict(hr)


@router.put("/{hr_id}", response_model=HRResponse)
async def update_hr(hr_id: int, request: HRUpdate, current_user=Depends(require_access(["hr", "director", "boss", "admin"]))):
    from app.database import AsyncSessionLocal
    from sqlalchemy import update as sa_update
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(HRModel).where(HRModel.id == hr_id))
        hr = result.scalar_one_or_none()
    if not hr:
        raise HTTPException(status_code=404, detail="HR not found")

    update_data = {}
    if request.hr_name:
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(HRModel).where(HRModel.hr_name == request.hr_name))
            existing = result.scalar_one_or_none()
        if existing and existing.id != hr_id:
            raise HTTPException(status_code=400, detail="HR name already exists")
        update_data["hr_name"] = request.hr_name
    if request.feishu_user_id is not None:
        update_data["feishu_user_id"] = request.feishu_user_id

    if update_data:
        async with AsyncSessionLocal() as session:
            await session.execute(sa_update(HRModel).where(HRModel.id == hr_id).values(**update_data))
            await session.commit()
            result = await session.execute(select(HRModel).where(HRModel.id == hr_id))
            hr = result.scalar_one_or_none()
    return _hr_to_dict(hr)


@router.delete("/{hr_id}")
async def delete_hr(hr_id: int, current_user=Depends(require_access(["hr", "director", "boss", "admin"]))):
    from app.database import AsyncSessionLocal
    from sqlalchemy import delete as sa_delete
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(HRModel).where(HRModel.id == hr_id))
        hr = result.scalar_one_or_none()
    if not hr:
        raise HTTPException(status_code=404, detail="HR not found")

    async with AsyncSessionLocal() as session:
        await session.execute(sa_delete(HRModel).where(HRModel.id == hr_id))
        await session.commit()
    return {"message": "HR deleted successfully"}
