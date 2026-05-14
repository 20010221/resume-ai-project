from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from app.models.db_repository import JobRepo
from app.models.job import JobModel
from app.schemas.job import JobCreate, JobUpdate, Job as JobSchema
from app.websocket_manager import manager
from app.middleware.auth_middleware import get_current_user, require_role, require_roles
from typing import List, Optional
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

class JobStatusUpdate(BaseModel):
    status: str

def _orm_to_dict(job: JobModel) -> dict:
    return {
        "id": job.id,
        "title": job.title,
        "salary_range": job.salary_range,
        "description": job.description,
        "requirements": job.requirements,
        "department": job.department,
        "job_category": job.job_category,
        "experience": job.experience,
        "education": job.education,
        "status": job.status,
        "interview_rounds": job.interview_rounds,
        "created_at": job.created_at.isoformat() if job.created_at else None,
    }

@router.post("/", response_model=JobSchema)
async def create_job(job: JobCreate, current_user: dict = Depends(require_role("director"))):
    try:
        data = {
            "title": job.title,
            "salary_range": job.salary_range or "",
            "description": job.description,
            "requirements": job.requirements,
            "department": job.department,
            "job_category": job.job_category,
            "experience": job.experience,
            "education": job.education,
            "status": job.status or "online"
        }
        new_job = await JobRepo.create(data)
        await manager.broadcast("job_created", "jobs")
        return _orm_to_dict(new_job)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建岗位失败: {str(e)}")

@router.get("/", response_model=List[JobSchema])
async def get_jobs(category: Optional[str] = None, search: Optional[str] = None, online_only: bool = False, current_user: dict = Depends(get_current_user)):
    try:
        jobs = await JobRepo.get_all(search=search)
        result = [_orm_to_dict(j) for j in jobs]
        if category:
            result = [j for j in result if j.get("job_category") == category]
        if online_only:
            result = [j for j in result if j.get("status") == "online"]
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取岗位列表失败: {str(e)}")

@router.get("/{job_id}", response_model=JobSchema)
async def get_job(job_id: int, current_user: dict = Depends(get_current_user)):
    try:
        job = await JobRepo.get_by_id(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="岗位不存在")
        return _orm_to_dict(job)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取岗位详情失败: {str(e)}")

@router.put("/{job_id}", response_model=JobSchema)
async def update_job(job_id: int, job: JobUpdate, current_user: dict = Depends(require_role("director"))):
    try:
        existing_job = await JobRepo.get_by_id(job_id)
        if not existing_job:
            raise HTTPException(status_code=404, detail="岗位不存在")
        update_data = {}
        if job.title is not None: update_data["title"] = job.title
        if job.salary_range is not None: update_data["salary_range"] = job.salary_range
        if job.description is not None: update_data["description"] = job.description
        if job.requirements is not None: update_data["requirements"] = job.requirements
        if job.department is not None: update_data["department"] = job.department
        if job.job_category is not None: update_data["job_category"] = job.job_category
        if job.experience is not None: update_data["experience"] = job.experience
        if job.education is not None: update_data["education"] = job.education
        if job.status is not None: update_data["status"] = job.status
        updated_job = await JobRepo.update(job_id, update_data)
        await manager.broadcast("job_updated", "jobs")
        return _orm_to_dict(updated_job)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新岗位失败: {str(e)}")

@router.patch("/{job_id}/status")
async def update_job_status(job_id: int, status_update: JobStatusUpdate, current_user: dict = Depends(require_roles(["director", "hr"]))):
    if status_update.status not in ("online", "offline"):
        raise HTTPException(status_code=400, detail="状态值必须为 online 或 offline")

    try:
        job = await JobRepo.get_by_id(job_id)
    except Exception as e:
        logger.error(f"查询岗位失败, job_id={job_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"查询岗位失败: {str(e)}")

    if not job:
        raise HTTPException(status_code=404, detail="岗位不存在")

    try:
        await JobRepo.update_status(job_id, status_update.status)
    except Exception as e:
        logger.error(f"更新岗位状态失败, job_id={job_id}, status={status_update.status}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"更新岗位状态失败: {str(e)}")

    try:
        await manager.broadcast("job_updated", {"id": job_id, "status": status_update.status})
    except Exception as e:
        logger.warning(f"广播岗位状态变更失败（不影响更新结果）: {str(e)}")

    return {"message": f"岗位状态已更新为 {status_update.status}", "status": status_update.status}

@router.delete("/{job_id}")
async def delete_job(job_id: int, current_user: dict = Depends(require_role("director"))):
    try:
        job = await JobRepo.get_by_id(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="岗位不存在")
        await JobRepo.delete(job_id)
        await manager.broadcast("job_deleted", {"id": job_id})
        return {"message": "岗位删除成功"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除岗位失败: {str(e)}")
