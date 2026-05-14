from fastapi import APIRouter, HTTPException, Query, Depends
from typing import List, Optional
from app.models.job_interviewer import JobInterviewer
from app.schemas.job_interviewer import JobInterviewerCreate, JobInterviewerUpdate, JobInterviewerResponse
from app.middleware.auth_middleware import require_access

router = APIRouter(prefix="/job-interviewers", tags=["job-interviewers"])

@router.get("/", response_model=List[JobInterviewerResponse])
async def list_job_interviewers(
    job_id: Optional[int] = Query(None, description="岗位ID，不传则返回所有"),
    current_user=Depends(require_access(["hr", "director", "boss", "admin"]))
):
    if job_id:
        interviewers = JobInterviewer.get_by_job_id(job_id)
    else:
        interviewers = JobInterviewer.get_all()
    return [i.to_dict() for i in interviewers]

@router.get("/names", response_model=List[str])
async def list_interviewer_names(current_user=Depends(require_access(["hr", "director", "boss", "admin"]))):
    return JobInterviewer.get_all_interviewers()

@router.get("/{interviewer_id}", response_model=JobInterviewerResponse)
async def get_job_interviewer(
    interviewer_id: int,
    current_user=Depends(require_access(["hr", "director", "boss", "admin"]))
):
    interviewer = JobInterviewer.get_by_id(interviewer_id)
    if not interviewer:
        raise HTTPException(status_code=404, detail="面试官不存在")
    return interviewer.to_dict()

@router.post("/", response_model=JobInterviewerResponse)
async def create_job_interviewer(
    request: JobInterviewerCreate,
    current_user=Depends(require_access(["hr", "director", "boss", "admin"]))
):
    try:
        interviewer = JobInterviewer.create(
            job_id=request.job_id,
            interviewer_name=request.interviewer_name,
            is_default=request.is_default,
            feishu_user_id=request.feishu_user_id
        )
        return interviewer.to_dict()
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/{interviewer_id}", response_model=JobInterviewerResponse)
async def update_job_interviewer(
    interviewer_id: int,
    request: JobInterviewerUpdate,
    current_user=Depends(require_access(["hr", "director", "boss", "admin"]))
):
    try:
        interviewer = JobInterviewer.update(
            interviewer_id,
            interviewer_name=request.interviewer_name,
            is_default=request.is_default,
            feishu_user_id=request.feishu_user_id
        )
        if not interviewer:
            raise HTTPException(status_code=404, detail="面试官不存在")
        return interviewer.to_dict()
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/{interviewer_id}")
async def delete_job_interviewer(
    interviewer_id: int,
    current_user=Depends(require_access(["hr", "director", "boss", "admin"]))
):
    try:
        success = JobInterviewer.delete(interviewer_id)
        if not success:
            raise HTTPException(status_code=404, detail="面试官不存在")
        return {"success": True, "message": "删除成功"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/{interviewer_id}/set-default", response_model=JobInterviewerResponse)
async def set_default_interviewer(
    interviewer_id: int,
    current_user=Depends(require_access(["hr", "director", "boss", "admin"]))
):
    try:
        interviewer = JobInterviewer.update(interviewer_id, is_default=True)
        if not interviewer:
            raise HTTPException(status_code=404, detail="面试官不存在")
        return interviewer.to_dict()
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/default/{job_id}")
async def get_default_interviewer(
    job_id: int,
    current_user=Depends(require_access(["hr", "director", "boss", "admin"]))
):
    name = JobInterviewer.get_default_interviewer(job_id)
    return {"job_id": job_id, "default_interviewer": name}
