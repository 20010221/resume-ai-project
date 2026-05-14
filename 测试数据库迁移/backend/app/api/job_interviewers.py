from fastapi import APIRouter, HTTPException, Query, Depends
from typing import List, Optional
from app.models.db_repository import JobInterviewerRepo
from app.models.job_interviewer import JobInterviewerModel
from app.schemas.job_interviewer import JobInterviewerCreate, JobInterviewerUpdate, JobInterviewerBatchUpdate, JobInterviewerResponse
from app.middleware.auth_middleware import require_access
from app.database import AsyncSessionLocal
from sqlalchemy import select, update as sa_update, delete as sa_delete, or_, and_

router = APIRouter(prefix="/job-interviewers", tags=["job-interviewers"])


def _to_dict(i: JobInterviewerModel) -> dict:
    return {
        "id": i.id,
        "job_id": i.job_id,
        "interviewer_name": i.interviewer_name,
        "interviewer_type": i.interviewer_type,
        "is_default": i.is_default,
        "feishu_user_id": i.feishu_user_id,
        "department": i.department,
        "contact": i.contact,
        "created_at": i.created_at.isoformat() if i.created_at else None,
    }


@router.get("/", response_model=List[JobInterviewerResponse])
async def list_job_interviewers(
    job_id: Optional[int] = Query(None, description="岗位ID，不传则返回所有"),
    include_general: bool = Query(True, description="是否包含通用面试官（job_id为空）"),
    current_user=Depends(require_access(["hr", "director", "boss", "admin"]))
):
    if job_id:
        if include_general:
            job_interviewers = await JobInterviewerRepo.get_by_job_id(job_id)
            general = await JobInterviewerRepo.get_unassigned_by_name("", "")
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(JobInterviewerModel).where(JobInterviewerModel.job_id.is_(None))
                    .order_by(JobInterviewerModel.interviewer_type, JobInterviewerModel.interviewer_name)
                )
                general = result.scalars().all()
            all_items = list(job_interviewers) + list(general)
        else:
            all_items = await JobInterviewerRepo.get_by_job_id(job_id)
    else:
        all_items = await JobInterviewerRepo.get_all()
    return [_to_dict(i) for i in all_items]


@router.get("/names", response_model=List[str])
async def list_interviewer_names(current_user=Depends(require_access(["hr", "director", "boss", "admin"]))):
    return await JobInterviewerRepo.get_all_names()


@router.get("/by-type/{job_id}", response_model=List[JobInterviewerResponse])
async def list_interviewers_by_type(
    job_id: int,
    interviewer_type: Optional[str] = Query(None, description="面试官类型：初试面试官/复试面试官"),
    current_user=Depends(require_access(["hr", "director", "boss", "admin"]))
):
    if interviewer_type:
        items = await JobInterviewerRepo.get_by_job_and_type(job_id, interviewer_type)
    else:
        items = await JobInterviewerRepo.get_by_job_id(job_id)
    return [_to_dict(i) for i in items]


@router.get("/{interviewer_id}", response_model=JobInterviewerResponse)
async def get_job_interviewer(
    interviewer_id: int,
    current_user=Depends(require_access(["hr", "director", "boss", "admin"]))
):
    item = await JobInterviewerRepo.get_by_id(interviewer_id)
    if not item:
        raise HTTPException(status_code=404, detail="面试官不存在")
    return _to_dict(item)


@router.post("/", response_model=List[JobInterviewerResponse])
async def create_job_interviewer(
    request: JobInterviewerCreate,
    current_user=Depends(require_access(["hr", "director", "boss", "admin"]))
):
    try:
        results = []
        job_ids = request.job_ids or [None]
        interviewer_types = request.interviewer_types or ["初试面试官"]

        for job_id in job_ids:
            for interviewer_type in interviewer_types:
                existing = await JobInterviewerRepo.find_existing(job_id, request.interviewer_name, interviewer_type)
                if existing:
                    continue

                data = {
                    "job_id": job_id,
                    "interviewer_name": request.interviewer_name,
                    "interviewer_type": interviewer_type,
                    "feishu_user_id": request.feishu_user_id,
                    "department": request.department,
                    "contact": request.contact,
                    "is_default": False
                }
                created = await JobInterviewerRepo.create(data)
                if created:
                    results.append(created)

        if not results:
            raise HTTPException(status_code=400, detail="创建面试官失败，可能已存在")
        return [_to_dict(r) for r in results]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/{interviewer_id}", response_model=JobInterviewerResponse)
async def update_job_interviewer(
    interviewer_id: int,
    request: JobInterviewerUpdate,
    current_user=Depends(require_access(["hr", "director", "boss", "admin"]))
):
    try:
        update_data = {}
        if request.job_id is not None: update_data["job_id"] = request.job_id
        if request.interviewer_name is not None: update_data["interviewer_name"] = request.interviewer_name
        if request.interviewer_type is not None: update_data["interviewer_type"] = request.interviewer_type
        if request.feishu_user_id is not None: update_data["feishu_user_id"] = request.feishu_user_id
        if request.department is not None: update_data["department"] = request.department
        if request.contact is not None: update_data["contact"] = request.contact

        updated = await JobInterviewerRepo.update(interviewer_id, update_data)
        if not updated:
            raise HTTPException(status_code=404, detail="面试官不存在")
        return _to_dict(updated)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/{interviewer_id}/batch", response_model=List[JobInterviewerResponse])
async def batch_update_job_interviewer(
    interviewer_id: int,
    request: JobInterviewerBatchUpdate,
    current_user=Depends(require_access(["hr", "director", "boss", "admin"]))
):
    try:
        old_item = await JobInterviewerRepo.get_by_id(interviewer_id)
        if not old_item:
            raise HTTPException(status_code=404, detail="面试官不存在")

        old_name = old_item.interviewer_name
        new_name = request.interviewer_name

        all_by_name = await JobInterviewerRepo.get_by_name(old_name)

        job_ids = request.job_ids or [i.job_id for i in all_by_name]
        interviewer_types = request.interviewer_types or [i.interviewer_type for i in all_by_name]

        await JobInterviewerRepo.delete_by_name(old_name)

        results = []
        for job_id in job_ids:
            for interviewer_type in interviewer_types:
                data = {
                    "job_id": job_id,
                    "interviewer_name": new_name or old_name,
                    "interviewer_type": interviewer_type,
                    "department": request.department,
                    "contact": request.contact,
                    "feishu_user_id": old_item.feishu_user_id,
                    "is_default": False
                }
                created = await JobInterviewerRepo.create(data)
                if created:
                    results.append(created)

        if not results:
            raise HTTPException(status_code=400, detail="更新面试官失败")
        return [_to_dict(r) for r in results]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/{interviewer_id}")
async def delete_job_interviewer(
    interviewer_id: int,
    current_user=Depends(require_access(["hr", "director", "boss", "admin"]))
):
    try:
        item = await JobInterviewerRepo.get_by_id(interviewer_id)
        if not item:
            raise HTTPException(status_code=404, detail="面试官不存在")
        await JobInterviewerRepo.delete(interviewer_id)
        return {"success": True, "message": "删除成功"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
