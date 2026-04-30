from fastapi import APIRouter, HTTPException, Depends
from typing import List
from app.models.hr import HR
from app.schemas.hr import HRCreate, HRUpdate, HRResponse
from app.middleware.auth_middleware import require_access

router = APIRouter(prefix="/hrs", tags=["hrs"])


@router.get("/", response_model=List[HRResponse])
async def list_hrs(current_user=Depends(require_access(["hr", "director", "boss", "admin"]))):
    hrs = HR.get_all()
    return [hr.to_dict() for hr in hrs]


@router.get("/names", response_model=List[str])
async def list_hr_names(current_user=Depends(require_access(["hr", "director", "boss", "admin"]))):
    return HR.get_all_names()


@router.get("/{hr_id}", response_model=HRResponse)
async def get_hr(hr_id: int, current_user=Depends(require_access(["hr", "director", "boss", "admin"]))):
    hr = HR.get_by_id(hr_id)
    if not hr:
        raise HTTPException(status_code=404, detail="HR not found")
    return hr.to_dict()


@router.post("/", response_model=HRResponse)
async def create_hr(request: HRCreate, current_user=Depends(require_access(["hr", "director", "boss", "admin"]))):
    existing = HR.get_by_name(request.hr_name)
    if existing:
        raise HTTPException(status_code=400, detail="HR name already exists")

    hr = HR.create(request.hr_name, request.feishu_user_id)
    if not hr:
        raise HTTPException(status_code=500, detail="Failed to create HR")
    return hr.to_dict()


@router.put("/{hr_id}", response_model=HRResponse)
async def update_hr(hr_id: int, request: HRUpdate, current_user=Depends(require_access(["hr", "director", "boss", "admin"]))):
    hr = HR.get_by_id(hr_id)
    if not hr:
        raise HTTPException(status_code=404, detail="HR not found")

    if request.hr_name and request.hr_name != hr.hr_name:
        existing = HR.get_by_name(request.hr_name)
        if existing:
            raise HTTPException(status_code=400, detail="HR name already exists")

    updated_hr = HR.update(hr_id, request.hr_name, request.feishu_user_id)
    if not updated_hr:
        raise HTTPException(status_code=500, detail="Failed to update HR")
    return updated_hr.to_dict()


@router.delete("/{hr_id}")
async def delete_hr(hr_id: int, current_user=Depends(require_access(["hr", "director", "boss", "admin"]))):
    hr = HR.get_by_id(hr_id)
    if not hr:
        raise HTTPException(status_code=404, detail="HR not found")

    success = HR.delete(hr_id)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to delete HR")
    return {"message": "HR deleted successfully"}
