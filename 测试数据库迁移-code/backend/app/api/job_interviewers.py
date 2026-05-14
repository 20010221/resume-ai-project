from fastapi import APIRouter, HTTPException, Query, Depends
from typing import List, Optional
from app.models.job_interviewer import JobInterviewer
from app.schemas.job_interviewer import JobInterviewerCreate, JobInterviewerUpdate, JobInterviewerBatchUpdate, JobInterviewerResponse
from app.middleware.auth_middleware import require_access

router = APIRouter(prefix="/job-interviewers", tags=["job-interviewers"])

@router.get("/", response_model=List[JobInterviewerResponse])
async def list_job_interviewers(
    job_id: Optional[int] = Query(None, description="岗位ID，不传则返回所有"),
    include_general: bool = Query(True, description="是否包含通用面试官（job_id为空）"),
    current_user=Depends(require_access(["hr", "director", "boss", "admin"]))
):
    if job_id:
        if include_general:
            interviewers = JobInterviewer.get_by_job_id_including_general(job_id)
        else:
            interviewers = JobInterviewer.get_by_job_id(job_id)
    else:
        interviewers = JobInterviewer.get_all()
    return [i.to_dict() for i in interviewers]

@router.get("/names", response_model=List[str])
async def list_interviewer_names(current_user=Depends(require_access(["hr", "director", "boss", "admin"]))):
    return JobInterviewer.get_all_interviewers()

@router.get("/by-type/{job_id}", response_model=List[JobInterviewerResponse])
async def list_interviewers_by_type(
    job_id: int,
    interviewer_type: Optional[str] = Query(None, description="面试官类型：初试面试官/复试面试官"),
    current_user=Depends(require_access(["hr", "director", "boss", "admin"]))
):
    if interviewer_type:
        interviewers = JobInterviewer.get_by_job_id_and_type(job_id, interviewer_type)
    else:
        interviewers = JobInterviewer.get_by_job_id(job_id)
    return [i.to_dict() for i in interviewers]

@router.get("/{interviewer_id}", response_model=JobInterviewerResponse)
async def get_job_interviewer(
    interviewer_id: int,
    current_user=Depends(require_access(["hr", "director", "boss", "admin"]))
):
    interviewer = JobInterviewer.get_by_id(interviewer_id)
    if not interviewer:
        raise HTTPException(status_code=404, detail="面试官不存在")
    return interviewer.to_dict()

@router.post("/", response_model=List[JobInterviewerResponse])
async def create_job_interviewer(
    request: JobInterviewerCreate,
    current_user=Depends(require_access(["hr", "director", "boss", "admin"]))
):
    try:
        results = JobInterviewer.create_batch(
            job_ids=request.job_ids,
            interviewer_name=request.interviewer_name,
            interviewer_types=request.interviewer_types,
            feishu_user_id=request.feishu_user_id,
            department=request.department,
            contact=request.contact
        )
        if not results:
            raise HTTPException(status_code=400, detail="创建面试官失败，可能已存在")
        return [r.to_dict() for r in results]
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
            job_id=request.job_id,
            interviewer_name=request.interviewer_name,
            interviewer_type=request.interviewer_type,
            feishu_user_id=request.feishu_user_id,
            department=request.department,
            contact=request.contact
        )
        if not interviewer:
            raise HTTPException(status_code=404, detail="面试官不存在")
        return interviewer.to_dict()
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/{interviewer_id}/batch", response_model=List[JobInterviewerResponse])
async def batch_update_job_interviewer(
    interviewer_id: int,
    request: JobInterviewerBatchUpdate,
    current_user=Depends(require_access(["hr", "director", "boss", "admin"]))
):
    try:
        old_interviewer = JobInterviewer.get_by_id(interviewer_id)
        if not old_interviewer:
            raise HTTPException(status_code=404, detail="面试官不存在")

        old_name = old_interviewer.interviewer_name
        new_name = request.interviewer_name

        results = JobInterviewer.batch_update_by_name(
            old_name=old_name,
            job_ids=request.job_ids,
            interviewer_types=request.interviewer_types,
            feishu_user_id=None,
            department=request.department,
            contact=request.contact
        )

        if new_name != old_name:
            for r in results:
                JobInterviewer.update(r.id, interviewer_name=new_name)
            results = JobInterviewer.get_by_name(new_name)

        if not results:
            raise HTTPException(status_code=400, detail="更新面试官失败")
        return [r.to_dict() for r in results]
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
        success = JobInterviewer.delete(interviewer_id)
        if not success:
            raise HTTPException(status_code=404, detail="面试官不存在")
        return {"success": True, "message": "删除成功"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
