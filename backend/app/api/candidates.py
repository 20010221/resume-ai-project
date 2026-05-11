from fastapi import APIRouter, UploadFile, File, Form, HTTPException, BackgroundTasks, Depends, Request
from fastapi.responses import StreamingResponse
from app.models.candidate import Candidate
from app.models.job import Job
from app.models.job_interviewer import JobInterviewer
from app.schemas.candidate import CandidateCreate, CandidateUpdate, CandidateResponse
from app.services.resume_service import ResumeService
from app.services.ai_service import AIService
from app.services.chunk_service import ChunkService
from app.services.webhook_service import webhook_service
from app.services.feishu_card_service import feishu_card_service
from app.services.ai_queue_manager import ai_queue_manager
from app.websocket_manager import manager
from app.middleware.auth_middleware import require_role, require_roles, require_access
from app.database import get_supabase
import os
import logging
import uuid
import shutil
import time
import io
import hashlib

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter()

resume_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), "database", "resumes")
os.makedirs(resume_dir, exist_ok=True)

ai_service = AIService()
chunk_service = ChunkService()
_resume_service = None

def get_resume_service():
    global _resume_service
    if _resume_service is None:
        _resume_service = ResumeService(get_supabase())
    return _resume_service

ALLOWED_EXTENSIONS = {'.pdf', '.docx', '.doc', '.txt'}
MAX_FILE_SIZE = 50 * 1024 * 1024

def validate_file(file: UploadFile):
    file_extension = os.path.splitext(file.filename)[1].lower()
    if file_extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"不支持的文件格式，仅支持: {', '.join(ALLOWED_EXTENSIONS)}")


@router.get("/stats")
async def get_candidate_stats(current_user=Depends(require_access(["director", "hr"]))):
    return Candidate.get_stats()


@router.get("/queue-status")
async def get_queue_status(current_user=Depends(require_access(["director", "hr", "boss"]))):
    status = ai_queue_manager.get_status()
    wait_time = ai_queue_manager.get_estimated_wait()
    return {
        **status,
        "estimated_wait_seconds": wait_time
    }


@router.get("/{candidate_id}/chunks")
async def get_resume_chunks(
    candidate_id: int,
    chunk_type: str = "hybrid",
    current_user=Depends(require_access(["director", "hr"])),
):
    candidate = Candidate.get_by_id(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="候选人不存在")
    if not candidate.resume_path:
        raise HTTPException(status_code=404, detail="简历文件不存在")

    try:
        text = await get_resume_service().extract_text_from_any(candidate.resume_path)
        if not text or not text.strip():
            return {"chunks": [], "summary": {"total_chunks": 0}}

        if chunk_type == "structure":
            chunks = chunk_service.chunk_by_structure(text)
        elif chunk_type == "recursive":
            chunks = chunk_service.chunk_recursive(text)
        else:
            chunks = chunk_service.chunk_hybrid(text)

        summary = chunk_service.get_chunk_summary(chunks)

        return {
            "chunks": [c.to_dict() for c in chunks],
            "summary": summary,
        }
    except Exception as e:
        logger.error(f"简历分块失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"简历分块失败: {str(e)}")


@router.get("/{candidate_id}/chunks/{chunk_id}")
async def get_resume_chunk(
    candidate_id: int,
    chunk_id: int,
    chunk_type: str = "hybrid",
    current_user=Depends(require_access(["director", "hr"])),
):
    candidate = Candidate.get_by_id(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="候选人不存在")
    if not candidate.resume_path:
        raise HTTPException(status_code=404, detail="简历文件不存在")

    try:
        text = await get_resume_service().extract_text_from_any(candidate.resume_path)
        if not text or not text.strip():
            raise HTTPException(status_code=404, detail="简历内容为空")

        if chunk_type == "structure":
            chunks = chunk_service.chunk_by_structure(text)
        elif chunk_type == "recursive":
            chunks = chunk_service.chunk_recursive(text)
        else:
            chunks = chunk_service.chunk_hybrid(text)

        for chunk in chunks:
            if chunk.id == chunk_id:
                return chunk.to_dict()

        raise HTTPException(status_code=404, detail=f"分块 {chunk_id} 不存在")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取简历分块失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取简历分块失败: {str(e)}")


@router.get("/{candidate_id}/resume-text")
async def get_resume_text(candidate_id: int, current_user=Depends(require_access(["director", "hr"]))):
    candidate = Candidate.get_by_id(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="候选人不存在")
    if not candidate.resume_path:
        return {"text": "简历文件不存在"}

    try:
        text = await get_resume_service().extract_text_from_any(candidate.resume_path)
        return {"text": text or "简历内容为空"}
    except Exception as e:
        logger.error(f"读取简历文本失败: {str(e)}")
        return {"text": f"读取简历失败: {str(e)}"}


@router.get("/{candidate_id}/resume-file")
async def get_resume_file(candidate_id: int, current_user=Depends(require_access(["director", "hr"]))):
    candidate = Candidate.get_by_id(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="候选人不存在")
    if not candidate.resume_path:
        raise HTTPException(status_code=404, detail="简历文件不存在")

    try:
        file_content = await get_resume_service().download(candidate.resume_path)
        file_name = os.path.basename(candidate.resume_path)

        ext = os.path.splitext(file_name)[1].lower()
        mime_types = {
            '.pdf': 'application/pdf',
            '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            '.txt': 'text/plain',
            '.doc': 'application/msword'
        }
        mime_type = mime_types.get(ext, 'application/octet-stream')

        return StreamingResponse(
            io.BytesIO(file_content),
            media_type=mime_type,
            headers={"Content-Disposition": f"inline; filename=\"{file_name}\""}
        )
    except Exception as e:
        logger.error(f"读取简历文件失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"读取简历文件失败: {str(e)}")


@router.get("/")
async def get_candidates(
    job_id: int = None,
    status: str = None,
    name: str = None,
    date_from: str = None,
    date_to: str = None,
    score_min: int = None,
    score_max: int = None,
    page: int = None,
    page_size: int = None,
    current_user=Depends(require_access(["director", "hr"]))
):
    user_role = current_user.get("role", "")
    hr_name = None
    director_job_ids = None

    if user_role == "hr":
        hr_name = current_user.get("display_name")
    elif user_role == "director":
        from app.database import supabase as _supabase
        director_name = current_user.get("display_name")
        try:
            ji_response = _supabase.table("job_interviewers").select("job_id").eq("interviewer_name", director_name).execute()
            director_job_ids = list(set([row["job_id"] for row in ji_response.data if row.get("job_id") is not None]))
        except Exception as e:
            logger.error(f"获取总监分配岗位失败: {str(e)}")
            director_job_ids = []

    if director_job_ids is not None:
        if not director_job_ids:
            return {"items": [], "total": 0, "page": page, "page_size": page_size}
        has_extra_filters = name or date_from or date_to or score_min is not None or score_max is not None
        if has_extra_filters or job_id or status:
            if job_id and job_id not in director_job_ids:
                return {"items": [], "total": 0, "page": page, "page_size": page_size}
            filtered_job_ids = [job_id] if job_id and job_id in director_job_ids else director_job_ids
            result = Candidate.get_by_job_ids(filtered_job_ids, page=page, page_size=page_size)
            if status:
                result["items"] = [c for c in result["items"] if c.status == status]
                result["total"] = len(result["items"])
            if name:
                result["items"] = [c for c in result["items"] if name.lower() in (c.name or "").lower()]
                result["total"] = len(result["items"])
            if date_from:
                result["items"] = [c for c in result["items"] if c.created_at and c.created_at >= date_from]
                result["total"] = len(result["items"])
            if date_to:
                result["items"] = [c for c in result["items"] if c.created_at and c.created_at <= date_to]
                result["total"] = len(result["items"])
            if score_min is not None:
                result["items"] = [c for c in result["items"] if c.score is not None and c.score >= score_min]
                result["total"] = len(result["items"])
            if score_max is not None:
                result["items"] = [c for c in result["items"] if c.score is not None and c.score <= score_max]
                result["total"] = len(result["items"])
            return result
        return Candidate.get_by_job_ids(director_job_ids, page=page, page_size=page_size)

    has_extra_filters = name or date_from or date_to or score_min is not None or score_max is not None
    if has_extra_filters or job_id or status:
        return Candidate.get_filtered(
            job_id=job_id, status=status, name=name,
            date_from=date_from, date_to=date_to,
            score_min=score_min, score_max=score_max,
            page=page, page_size=page_size,
            hr_name=hr_name
        )
    return Candidate.get_all(page=page, page_size=page_size, hr_name=hr_name)


@router.get("/{candidate_id}", response_model=CandidateResponse)
async def get_candidate(candidate_id: int, current_user=Depends(require_access(["director", "hr"]))):
    candidate = Candidate.get_by_id(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="候选人不存在")

    user_role = current_user.get("role", "")

    if user_role == "hr":
        if candidate.hr_name != current_user.get("display_name"):
            raise HTTPException(status_code=403, detail="权限不足")
    elif user_role == "director":
        from app.database import supabase as _supabase
        director_name = current_user.get("display_name")
        try:
            ji_response = _supabase.table("job_interviewers").select("job_id").eq("interviewer_name", director_name).execute()
            director_job_ids = list(set([row["job_id"] for row in ji_response.data if row.get("job_id") is not None]))
        except Exception as e:
            logger.error(f"获取总监分配岗位失败: {str(e)}")
            director_job_ids = []
        if candidate.job_id not in director_job_ids:
            raise HTTPException(status_code=403, detail="权限不足")

    return candidate


@router.post("/", response_model=CandidateResponse)
async def create_candidate(candidate: CandidateCreate, current_user=Depends(require_access(["hr"]))):
    if candidate.email:
        existing = Candidate.get_by_email(candidate.email)
        if existing:
            raise HTTPException(status_code=400, detail="该邮箱已存在")
    result = Candidate.create(candidate)
    await manager.broadcast("candidate_created", "candidates")
    return result


@router.post("/upload-resume-auto")
async def upload_resume_and_create(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    job_id: int = Form(None),
    name: str = Form(None),
    email: str = Form(None),
    phone: str = Form(None),
    current_user=Depends(require_roles(["hr", "director"]))
):
    logger.info(f"开始处理简历上传, 文件: {file.filename}, 岗位ID={job_id}")

    validate_file(file)

    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail=f"文件大小超过限制（最大{MAX_FILE_SIZE // (1024*1024)}MB)")

    file_hash = hashlib.md5(f"{file.filename}_{len(content)}".encode()).hexdigest()

    if email and email != f"unknown_{uuid.uuid4().hex[:8]}@unknown.local":
        existing_email = Candidate.get_by_email(email)
        if existing_email:
            raise HTTPException(
                status_code=409,
                detail={
                    "message": "该邮箱已存在",
                    "existing_candidate": {
                        "id": existing_email.id,
                        "name": existing_email.name,
                        "email": existing_email.email,
                        "status": existing_email.status
                    }
                }
            )

    created_candidate = None
    storage_path = None
    temp_file_path = None
    resume_text = None

    try:
        import tempfile
        file_extension = os.path.splitext(file.filename)[1].lower()
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_extension) as temp_file:
            temp_file.write(content)
            temp_file_path = temp_file.name
        logger.info(f"简历文件临时保存成功: {temp_file_path}")

        resume_text = await get_resume_service().extract_text(temp_file_path)
        logger.info(f"简历文本提取完成, 长度={len(resume_text) if resume_text else 0}字符")

        candidate_name = name or os.path.splitext(os.path.basename(file.filename))[0]
        candidate_email = email or f"unknown_{uuid.uuid4().hex[:8]}@unknown.local"
        candidate_phone = phone

        if not job_id and resume_text and resume_text.strip():
            logger.info(f"开始自动岗位匹配: {file.filename}")
            jobs = Job.get_all()
            if jobs:
                best_match = None
                best_score = 0
                for job in jobs:
                    job_text = f"{job.title} {job.description} {job.requirements} {job.experience} {job.education}"
                    score = 0
                    for word in job_text.lower().split():
                        if word in resume_text.lower():
                            score += 1
                    if score > best_score:
                        best_score = score
                        best_match = job
                if best_match:
                    job_id = best_match.id
                    logger.info(f"自动匹配成功: 岗位ID={job_id}, 岗位={best_match.title}")

        candidate_data = CandidateCreate(
            name=candidate_name,
            email=candidate_email,
            phone=candidate_phone,
            job_id=job_id,
            resume_path=None,
            education=None,
            major=None,
            work_years=None,
            skills=None,
            processing_status="pending",
            hr_name=current_user.get("display_name") if current_user else None
        )

        created_candidate = Candidate.create(candidate_data)
        logger.info(f"候选人创建成功: ID={created_candidate.id}, 姓名={created_candidate.name}, 岗位ID={created_candidate.job_id}")

        upload_result = await get_resume_service().upload(content, file.filename, created_candidate.id)
        if upload_result.get("success"):
            storage_path = upload_result.get("path")
            logger.info(f"简历已上传: {storage_path}")
        else:
            logger.warning(f"上传失败，使用本地存储: {upload_result.get('error')}")
            final_filename = f"{created_candidate.id}_{uuid.uuid4()}{file_extension}"
            final_file_path = os.path.join(resume_dir, final_filename)
            shutil.move(temp_file_path, final_file_path)
            storage_path = f"local://{final_filename}"
            logger.info(f"简历文件保存到本地: {final_file_path}")

        if temp_file_path and os.path.exists(temp_file_path):
            os.remove(temp_file_path)

        Candidate.update(created_candidate.id, CandidateUpdate(resume_path=storage_path, processing_status="pending"))
        logger.info(f"候选人简历路径已更新，状态: pending: 候选人ID={created_candidate.id}")

        await manager.broadcast("candidate_created", {"id": created_candidate.id, "name": created_candidate.name})
        logger.info(f"已广播候选人创建事件: ID={created_candidate.id}")

        if background_tasks and resume_text and resume_text.strip():
            background_tasks.add_task(process_ai_analysis, created_candidate.id, resume_text)
            logger.info(f"已添加后台AI分析任务: 候选人ID={created_candidate.id}")

        created_candidate = Candidate.get_by_id(created_candidate.id)

        return {
            "message": "简历上传成功，候选人已创建，AI分析已加入队列",
            "candidate": created_candidate,
            "ai_analysis_queued": True
        }
    except HTTPException:
        if temp_file_path and os.path.exists(temp_file_path):
            try:
                os.remove(temp_file_path)
                logger.info(f"临时文件已清理（HTTPException）: {temp_file_path}")
            except Exception as cleanup_error:
                logger.warning(f"临时文件清理失败: {cleanup_error}")
        raise
    except Exception as e:
        logger.error(f"简历上传失败: {str(e)}", exc_info=True)
        if temp_file_path and os.path.exists(temp_file_path):
            try:
                os.remove(temp_file_path)
                logger.info(f"临时文件已清理（Exception）: {temp_file_path}")
            except Exception as cleanup_error:
                logger.warning(f"临时文件清理失败: {cleanup_error}")
        if created_candidate:
            try:
                Candidate.delete(created_candidate.id)
                logger.info(f"已回滚创建的候选人: ID={created_candidate.id}")
            except Exception as rollback_error:
                logger.warning(f"候选人回滚失败: {rollback_error}")
        raise HTTPException(status_code=500, detail=f"简历上传失败: {str(e)}")


@router.put("/{candidate_id}", response_model=CandidateResponse)
async def update_candidate(candidate_id: int, candidate: CandidateUpdate, current_user=Depends(require_access(["hr"]))):
    updated_candidate = Candidate.update(candidate_id, candidate)
    if not updated_candidate:
        raise HTTPException(status_code=404, detail="候选人不存在")
    await manager.broadcast("candidate_updated", "candidates")
    return updated_candidate


@router.delete("/{candidate_id}")
async def delete_candidate(candidate_id: int, current_user=Depends(require_access(["hr"]))):
    candidate = Candidate.get_by_id(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="候选人不存在")

    resume_path = candidate.resume_path

    success = Candidate.delete(candidate_id)
    if not success:
        raise HTTPException(status_code=404, detail="候选人删除失败")

    if resume_path:
        try:
            await get_resume_service().delete_from_any(resume_path)
            logger.info(f"简历文件已删除: {resume_path}")
        except Exception as e:
            logger.warning(f"简历文件删除失败: {str(e)}")

    await manager.broadcast("candidate_deleted", {"id": candidate_id})
    return {"message": "候选人删除成功"}


@router.put("/{candidate_id}/approve")
async def approve_candidate(candidate_id: int, current_user=Depends(require_access(["director", "hr"]))):
    from app.database import supabase
    candidate = Candidate.get_by_id(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="候选人不存在")

    logger.info(f"总监 {current_user.get('email')} 尝试通过初筛候选人 {candidate_id}，当前状态: {candidate.status}")

    if candidate.status != "待筛选":
        raise HTTPException(status_code=409, detail=f"候选人当前状态为'{candidate.status}'，只能对'待筛选'状态的候选人执行此操作。请刷新页面查看最新状态。")

    try:
        update_data = {
            "status": "通过初筛",
            "read_status": "已读"
        }
        response = supabase.table("candidates").update(update_data).eq("id", candidate_id).eq("status", "待筛选").execute()
        if not response.data:
            raise HTTPException(status_code=409, detail="候选人状态已被其他用户修改，请刷新后重试")
    except HTTPException:
        raise
    except Exception as e:
        if "status_changed_at" in str(e):
            response = supabase.table("candidates").update({
                "status": "通过初筛",
                "read_status": "已读"
            }).eq("id", candidate_id).eq("status", "待筛选").execute()
            if not response.data:
                raise HTTPException(status_code=409, detail="候选人状态已被其他用户修改，请刷新后重试")
        else:
            raise

    from app.models.interview import Interview
    from app.schemas.interview import InterviewCreate
    existing = Interview.get_by_candidate_id(candidate_id)
    if not existing:
        auto_interview = InterviewCreate(
            candidate_id=candidate_id,
            interviewer="",
            interview_date=None,
            interview_type=None,
        )
        Interview.create(auto_interview)
        logger.info(f"候选人 {candidate_id} 通过初筛，已自动创建面试记录")
        await manager.broadcast("interview_created", {"candidate_id": candidate_id})

    await manager.broadcast("candidate_updated", {"id": candidate_id, "status": "通过初筛"})
    try:
        await webhook_service.notify_status_change(
            name=candidate.name,
            status="通过初筛",
            operator=current_user.get("email")
        )
    except Exception as webhook_error:
        logger.warning(f"Webhook通知发送失败: {webhook_error}")
    return {"message": "候选人已通过初筛", "candidate": Candidate.get_by_id(candidate_id)}


@router.put("/{candidate_id}/reject")
async def reject_candidate(candidate_id: int, current_user=Depends(require_access(["director", "hr"]))):
    from app.database import supabase
    candidate = Candidate.get_by_id(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="候选人不存在")

    logger.info(f"总监 {current_user.get('email')} 尝试标记待淘汰候选人 {candidate_id}，当前状态: {candidate.status}")

    if candidate.status != "待筛选":
        raise HTTPException(status_code=409, detail=f"候选人当前状态为'{candidate.status}'，只能对'待筛选'状态的候选人执行此操作。请刷新页面查看最新状态。")

    try:
        response = supabase.table("candidates").update({
            "status": "待淘汰",
            "read_status": "已读"
        }).eq("id", candidate_id).eq("status", "待筛选").execute()
        if not response.data:
            raise HTTPException(status_code=409, detail="候选人状态已被其他用户修改，请刷新后重试")
    except HTTPException:
        raise
    except Exception as e:
        if "status_changed_at" in str(e):
            response = supabase.table("candidates").update({
                "status": "待淘汰",
                "read_status": "已读"
            }).eq("id", candidate_id).eq("status", "待筛选").execute()
            if not response.data:
                raise HTTPException(status_code=409, detail="候选人状态已被其他用户修改，请刷新后重试")
        else:
            raise

    await manager.broadcast("candidate_updated", "candidates")
    try:
        await webhook_service.notify_status_change(
            name=candidate.name,
            status="待淘汰",
            operator=current_user.get("email")
        )
    except Exception as webhook_error:
        logger.warning(f"Webhook通知发送失败: {webhook_error}")
    return {"message": "候选人已标记待淘汰", "candidate": Candidate.get_by_id(candidate_id)}


@router.put("/{candidate_id}/reconsider")
async def reconsider_candidate(candidate_id: int, current_user=Depends(require_access(["director", "hr"]))):
    from app.database import supabase
    candidate = Candidate.get_by_id(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="候选人不存在")

    logger.info(f"总监 {current_user.get('email')} 尝试复核候选人 {candidate_id}，当前状态: {candidate.status}")

    if candidate.status != "待淘汰":
        raise HTTPException(status_code=409, detail=f"候选人当前状态为'{candidate.status}'，只能对'待淘汰'状态的候选人执行此操作。请刷新页面查看最新状态。")

    try:
        response = supabase.table("candidates").update({
            "status": "待筛选",
            "read_status": "已读"
        }).eq("id", candidate_id).eq("status", "待淘汰").execute()
        if not response.data:
            raise HTTPException(status_code=409, detail="候选人状态已被其他用户修改，请刷新后重试")
    except HTTPException:
        raise
    except Exception as e:
        if "status_changed_at" in str(e):
            response = supabase.table("candidates").update({
                "status": "待筛选",
                "read_status": "已读"
            }).eq("id", candidate_id).eq("status", "待淘汰").execute()
            if not response.data:
                raise HTTPException(status_code=409, detail="候选人状态已被其他用户修改，请刷新后重试")
        else:
            raise

    await manager.broadcast("candidate_updated", {"id": candidate_id, "status": "待筛选（复核）"})
    try:
        await webhook_service.notify_status_change(
            name=candidate.name,
            status="待筛选（复核）",
            operator=current_user.get("email")
        )
    except Exception as webhook_error:
        logger.warning(f"Webhook通知发送失败: {webhook_error}")
    return {"message": "候选人已标记待复核", "candidate": Candidate.get_by_id(candidate_id)}


async def process_ai_analysis(candidate_id: int, resume_text: str = None):
    task_id = f"candidate_{candidate_id}_{int(time.time())}"
    try:
        await ai_queue_manager.acquire(task_id, candidate_id)
        logger.info(f"开始AI分析候选人 {candidate_id}")

        candidate = Candidate.get_by_id(candidate_id)
        if not candidate:
            logger.warning(f"候选人 {candidate_id} 不存在")
            return

        job_id = candidate.job_id
        logger.info(f"候选人 {candidate_id} 的岗位ID: {job_id}")

        Candidate.update(candidate_id, CandidateUpdate(processing_status="extracting"))
        logger.info(f"候选人 {candidate_id} 状态更新为: extracting")

        if resume_text is None:
            if candidate and candidate.resume_path:
                resume_text = await get_resume_service().extract_text_from_any(candidate.resume_path)

        if not resume_text or not resume_text.strip():
            logger.warning(f"候选人 {candidate_id} 简历文本为空")
            Candidate.update(candidate_id, CandidateUpdate(processing_status="failed"))
            return

        extracted_info, extract_method = await ai_service.extract_resume_profile(resume_text)
        logger.info(f"候选人 {candidate_id} AI解析完成，提取到字段: {list(extracted_info.keys())}, 方法: {extract_method}")

        update_data = {}
        if extracted_info.get("name"):
            update_data["name"] = extracted_info["name"]
        if extracted_info.get("email"):
            update_data["email"] = extracted_info["email"]
        if extracted_info.get("phone"):
            update_data["phone"] = extracted_info["phone"]
        if extracted_info.get("education"):
            update_data["education"] = extracted_info["education"]
        if extracted_info.get("major"):
            update_data["major"] = extracted_info["major"]
        if extracted_info.get("work_years"):
            update_data["work_years"] = extracted_info["work_years"]
        if extracted_info.get("skills"):
            update_data["skills"] = extracted_info["skills"]

        if update_data:
            Candidate.update(candidate_id, CandidateUpdate(**update_data))
            logger.info(f"候选人 {candidate_id} 信息已更新")

        Candidate.update(candidate_id, CandidateUpdate(processing_status="scoring"))
        logger.info(f"候选人 {candidate_id} 状态更新为: scoring")

        score_result = await ai_service._generate_score(resume_text, job_id=job_id)
        if isinstance(score_result, dict) and score_result.get("score") is not None:
            Candidate.update(candidate_id, CandidateUpdate(
                score=score_result.get("score"),
                score_reason=score_result.get("reason"),
                score_highlights="|||".join(score_result.get("highlights", [])) if score_result.get("highlights") else None,
                score_concerns="|||".join(score_result.get("concerns", [])) if score_result.get("concerns") else None,
                recommendation=score_result.get("recommendation")
            ))
            logger.info(f"候选人 {candidate_id} AI评分完成: {score_result.get('score')}, 推荐={score_result.get('recommendation')}")
        else:
            logger.warning(f"候选人 {candidate_id} AI评分失败，不更新评分结果")

        Candidate.update(candidate_id, CandidateUpdate(processing_status="completed"))
        logger.info(f"候选人 {candidate_id} AI分析全部完成，状态更新为: completed")

        # AI分析完成通知（仅webhook文本通知，HR在前端界面查看结果）
        if isinstance(score_result, dict) and score_result.get("score") is not None:
            try:
                job = Job.get_by_id(job_id) if job_id else None
                highlights = score_result.get("highlights", [])[:3] if score_result.get("highlights") else []
                
                await webhook_service.notify_ai_completed(
                    candidate_name=candidate.name,
                    job_title=job.title if job else None,
                    score=score_result.get("score", 0),
                    recommendation=score_result.get("recommendation", "待定"),
                    highlights=highlights
                )
            except Exception as webhook_error:
                logger.warning(f"AI分析完成通知发送失败: {webhook_error}")
            
            try:
                from app.services.feishu_card_service import feishu_card_service
                updated_candidate = Candidate.get_by_id(candidate_id)
                await feishu_card_service.send_candidate_refresh_notification(
                    candidate=updated_candidate,
                    job=job
                )
                logger.info(f"候选人 {candidate_id} AI分析完成飞书卡片通知已发送")
            except Exception as feishu_error:
                logger.warning(f"发送AI分析完成飞书卡片通知失败: {feishu_error}")

        await manager.broadcast("candidate_updated", "candidates")
        logger.info(f"已广播候选人 {candidate_id} 更新事件")

    except Exception as ai_error:
        logger.error(f"AI分析失败: {str(ai_error)}")
        try:
            Candidate.update(candidate_id, CandidateUpdate(processing_status="failed"))
            logger.info(f"候选人 {candidate_id} 状态更新为: failed")
        except:
            pass
    finally:
        ai_queue_manager.release(task_id)


@router.post("/upload-resume/{candidate_id}")
async def upload_resume(candidate_id: int, background_tasks: BackgroundTasks, file: UploadFile = File(...), job_id: int = Form(None), current_user=Depends(require_roles(["hr", "director"]))):
    candidate = Candidate.get_by_id(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="候选人不存在")

    allowed_extensions = {'.pdf', '.docx', '.txt'}
    file_extension = os.path.splitext(file.filename)[1].lower()
    if file_extension not in allowed_extensions:
        raise HTTPException(status_code=400, detail=f"不支持的文件格式，仅支持: {', '.join(allowed_extensions)}")

    try:
        content = await file.read()
        upload_result = await get_resume_service().upload(content, file.filename, candidate_id)

        if upload_result.get("success"):
            file_path = upload_result.get("path")
        else:
            file_path = await get_resume_service().save_resume(candidate_id, file, resume_dir)

        Candidate.update_resume_path(candidate_id, file_path)

        resume_text = await get_resume_service().extract_text_from_any(file_path)
        extracted_info = {}
        if resume_text and resume_text.strip():
            try:
                result = await ai_service.extract_resume_profile(resume_text)
                if isinstance(result, tuple):
                    extracted_info, _ = result
                else:
                    extracted_info = result or {}
            except Exception:
                extracted_info = {}

        if not job_id and not candidate.job_id and resume_text and resume_text.strip():
            jobs = Job.get_all()
            if jobs:
                best_match = None
                best_score = 0
                for job in jobs:
                    job_text = f"{job.title} {job.description} {job.requirements}"
                    score = 0
                    for word in job_text.lower().split():
                        if word in resume_text.lower():
                            score += 1
                    if score > best_score:
                        best_score = score
                        best_match = job
                if best_match:
                    job_id = best_match.id

        if extracted_info:
            update_data = {}
            if extracted_info.get("name"):
                update_data["name"] = extracted_info["name"]
            if extracted_info.get("email"):
                update_data["email"] = extracted_info["email"]
            if extracted_info.get("phone"):
                update_data["phone"] = extracted_info["phone"]
            if extracted_info.get("education"):
                update_data["education"] = extracted_info["education"]
            if extracted_info.get("major"):
                update_data["major"] = extracted_info["major"]
            if extracted_info.get("experience") or extracted_info.get("work_years"):
                update_data["work_years"] = extracted_info.get("work_years") or extracted_info.get("experience")
            if extracted_info.get("skills"):
                update_data["skills"] = extracted_info["skills"]
            if job_id:
                update_data["job_id"] = job_id
            if update_data:
                Candidate.update(candidate_id, CandidateUpdate(**update_data))

        await manager.broadcast("candidate_updated", {"id": candidate_id, "event": "resume_uploaded"})

        if background_tasks:
            background_tasks.add_task(process_ai_analysis, candidate_id)

        return {
            "message": "简历上传成功，AI分析正在进行中",
            "file_path": file_path,
            "extracted_info": extracted_info
        }

    except Exception as e:
        logger.error(f"简历上传失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"简历上传失败: {str(e)}")
