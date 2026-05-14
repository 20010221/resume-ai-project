from fastapi import APIRouter, Depends, HTTPException
from app.models.job import Job
from app.schemas.job import JobCreate, JobUpdate, Job as JobSchema
from app.websocket_manager import manager
from app.middleware.auth_middleware import get_current_user, require_role
from typing import List, Optional

router = APIRouter()

@router.post("/", response_model=JobSchema)
async def create_job(job: JobCreate, current_user: dict = Depends(require_role("director"))):
    """创建新岗位"""
    try:
        new_job = Job.create(
            title=job.title,
            salary_range=job.salary_range or "",
            description=job.description,
            requirements=job.requirements,
            department=job.department,
            job_category=job.job_category,
            experience=job.experience,
            education=job.education
        )
        # 发送WebSocket通知
        await manager.broadcast("job_created", "jobs")
        return new_job.to_dict()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建岗位失败: {str(e)}")

@router.get("/", response_model=List[JobSchema])
async def get_jobs(category: Optional[str] = None, current_user: dict = Depends(get_current_user)):
    """获取岗位列表"""
    try:
        if category:
            jobs = Job.get_by_category(category)
        else:
            jobs = Job.get_all()
        return [job.to_dict() for job in jobs]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取岗位列表失败: {str(e)}")

@router.get("/{job_id}", response_model=JobSchema)
async def get_job(job_id: int, current_user: dict = Depends(get_current_user)):
    """获取岗位详情"""
    try:
        job = Job.get_by_id(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="岗位不存在")
        return job.to_dict()
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取岗位详情失败: {str(e)}")

@router.put("/{job_id}", response_model=JobSchema)
async def update_job(job_id: int, job: JobUpdate, current_user: dict = Depends(require_role("director"))):
    """更新岗位信息"""
    try:
        existing_job = Job.get_by_id(job_id)
        if not existing_job:
            raise HTTPException(status_code=404, detail="岗位不存在")
        updated_job = existing_job.update(
            title=job.title,
            salary_range=job.salary_range or "",
            description=job.description,
            requirements=job.requirements,
            department=job.department,
            job_category=job.job_category,
            experience=job.experience,
            education=job.education
        )
        # 发送WebSocket通知
        await manager.broadcast("job_updated", "jobs")
        return updated_job.to_dict()
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新岗位失败: {str(e)}")

@router.delete("/{job_id}")
async def delete_job(job_id: int, current_user: dict = Depends(require_role("director"))):
    """删除岗位"""
    try:
        job = Job.get_by_id(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="岗位不存在")
        job.delete()
        # 发送WebSocket通知
        await manager.broadcast("job_deleted", {"id": job_id})
        return {"message": "岗位删除成功"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除岗位失败: {str(e)}")
