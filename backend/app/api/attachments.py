from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, Request, Form, Query
from fastapi.responses import StreamingResponse
from app.models.candidate import Candidate
from app.middleware.auth_middleware import require_access
from app.database import get_supabase
import os
import logging
import uuid
import mimetypes
import io
import re
import json
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter()

attachment_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), "database", "attachments")
os.makedirs(attachment_dir, exist_ok=True)

ALLOWED_ATTACHMENT_EXTENSIONS = {'.pdf', '.mov', '.mp4', '.jpg', '.jpeg', '.png', '.gif', '.webp', '.zip', '.avi', '.mkv', '.webm', '.wmv'}  # 原值: {'.pdf', '.mov', '.mp4', '.jpg', '.jpeg', '.png', '.gif', '.webp', '.zip'}  # [ENHANCE-UPLOAD] 新增视频格式
MAX_ATTACHMENT_SIZE = 1 * 1024 * 1024 * 1024  # 原值: 20 * 1024 * 1024 (20MB)  # [ENHANCE-UPLOAD] 提升到1GB


def _get_candidate_attachments(candidate_id: int):
    supabase = get_supabase()
    response = supabase.table("candidates").select("attachments").eq("id", candidate_id).execute()
    if not response.data:
        return None
    return response.data[0].get("attachments") or []


def _update_candidate_attachments(candidate_id: int, attachments: list):
    supabase = get_supabase()
    response = supabase.table("candidates").update({"attachments": attachments}).eq("id", candidate_id).execute()
    if not response.data:
        raise HTTPException(status_code=404, detail="候选人不存在")
    return response.data[0]


def _save_attachment_file(file_content: bytes, candidate_id: int, filename: str) -> str:
    candidate_dir = os.path.join(attachment_dir, str(candidate_id))
    os.makedirs(candidate_dir, exist_ok=True)
    file_uuid = uuid.uuid4().hex[:8]
    safe_filename = f"{file_uuid}_{filename}"
    file_path = os.path.join(candidate_dir, safe_filename)
    with open(file_path, "wb") as f:
        f.write(file_content)
    return file_path


def _delete_attachment_file(file_path: str):
    if os.path.exists(file_path):
        os.remove(file_path)


def _create_upload_record(candidate_id: int, candidate_name: str, job_title: str,
                          file_name: str, file_type: str, file_size: int,
                          attachment_index: int, uploaded_by: str):
    """[ENHANCE-UPLOAD] 创建上传记录"""
    supabase = get_supabase()
    record = {
        "candidate_id": candidate_id,
        "candidate_name": candidate_name,
        "job_title": job_title,
        "file_name": file_name,
        "file_type": file_type,
        "file_size": file_size,
        "attachment_index": attachment_index,
        "uploaded_by": uploaded_by,
    }
    response = supabase.table("upload_records").insert(record).execute()
    return response.data[0] if response.data else None


@router.get("/upload-records")
async def get_upload_records(
    page: int = Query(1, ge=1, description="页码，从1开始"),
    page_size: int = Query(10, ge=1, le=100, description="每页数量，1-100之间"),
    current_user=Depends(require_access(["hr", "director", "boss"]))
):
    """[ENHANCE-UPLOAD] 获取当天的上传记录列表"""
    from datetime import datetime
    try:
        supabase = get_supabase()
        today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0).isoformat()

        logger.info(f"Fetching upload records: page={page}, page_size={page_size}, today_start={today_start}")
        
        query = supabase.table("upload_records").select("*", count="exact").gte("created_at", today_start).order("created_at", desc=True)
        start = (page - 1) * page_size
        end = start + page_size - 1
        query = query.range(start, end)
        response = query.execute()

        for record in response.data:
            candidate_id = record.get('candidate_id')
            if candidate_id:
                try:
                    candidate = supabase.table("candidates").select("attachments").eq("id", candidate_id).execute()
                    if candidate.data:
                        attachments = candidate.data[0].get('attachments', [])
                        record['attachment_count'] = len(attachments) if attachments else 0
                    else:
                        record['attachment_count'] = 0
                except Exception as e:
                    logger.warning(f"Failed to get attachments for candidate {candidate_id}: {str(e)}")
                    record['attachment_count'] = 0
            else:
                record['attachment_count'] = 0

        total = response.count if hasattr(response, 'count') and response.count is not None else len(response.data)
        logger.info(f"Successfully fetched {len(response.data)} upload records, total={total}")
        
        return {
            "items": response.data,
            "total": total,
            "page": page,
            "page_size": page_size
        }
    except Exception as e:
        logger.error(f"Error fetching upload records: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取上传记录失败: {str(e)}")


@router.post("/upload-records")
async def create_upload_record(
    candidate_id: int,
    file_name: str,
    file_type: str = None,
    file_size: int = None,
    attachment_index: int = None,
    current_user=Depends(require_access(["hr", "director", "boss"]))
):
    """[ENHANCE-UPLOAD] 手动创建上传记录"""
    from app.models.candidate import Candidate
    candidate = Candidate.get_by_id(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="候选人不存在")

    candidate_name = candidate.name
    job_title = None
    if candidate.job_id:
        from app.models.job import Job
        job = Job.get_by_id(candidate.job_id)
        if job:
            job_title = job.title

    record = _create_upload_record(
        candidate_id=candidate_id,
        candidate_name=candidate_name,
        job_title=job_title,
        file_name=file_name,
        file_type=file_type,
        file_size=file_size,
        attachment_index=attachment_index,
        uploaded_by=current_user.get("email", "unknown")
    )
    return record


@router.delete("/upload-records")
async def clear_upload_records(
    current_user=Depends(require_access(["hr", "director", "boss"]))
):
    """[ENHANCE-UPLOAD] 清除所有上传记录（仅清列表，不删文件）"""
    supabase = get_supabase()
    supabase.table("upload_records").delete().neq("id", 0).execute()
    return {"message": "上传记录已清除"}


@router.post("/{candidate_id}/attachments")
async def upload_attachment(
    candidate_id: int,
    file: UploadFile = File(...),
    current_user=Depends(require_access(["hr", "director", "boss"]))
):
    candidate = Candidate.get_by_id(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="候选人不存在")

    file_extension = os.path.splitext(file.filename)[1].lower()
    if file_extension not in ALLOWED_ATTACHMENT_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"不支持的文件格式，仅支持: {', '.join(ALLOWED_ATTACHMENT_EXTENSIONS)}")

    content = await file.read()
    if len(content) > MAX_ATTACHMENT_SIZE:
        raise HTTPException(status_code=400, detail=f"文件大小超过限制（最大{MAX_ATTACHMENT_SIZE // (1024*1024)}MB）")

    attachments = _get_candidate_attachments(candidate_id)
    if attachments is None:
        raise HTTPException(status_code=404, detail="候选人不存在")

    file_path = _save_attachment_file(content, candidate_id, file.filename)
    attachment_id = uuid.uuid4().hex
    file_size = len(content)
    mime_type, _ = mimetypes.guess_type(file.filename)

    attachment = {
        "id": attachment_id,
        "filename": file.filename,
        "url": f"/api/candidates/{candidate_id}/attachments/{len(attachments)}/file",
        "size": file_size,
        "type": mime_type or "application/octet-stream",
        "uploaded_at": __import__("datetime").datetime.now().isoformat()
    }

    attachments.append(attachment)
    _update_candidate_attachments(candidate_id, attachments)

    logger.info(f"附件上传成功: 候选人ID={candidate_id}, 文件={file.filename}, 大小={file_size}")

    job_title = None
    if candidate.job_id:
        from app.models.job import Job
        job = Job.get_by_id(candidate.job_id)
        if job:
            job_title = job.title
    _create_upload_record(
        candidate_id=candidate_id,
        candidate_name=candidate.name,
        job_title=job_title,
        file_name=file.filename,
        file_type=mime_type or "application/octet-stream",
        file_size=file_size,
        attachment_index=len(attachments) - 1,
        uploaded_by=current_user.get("email", "unknown")
    )

    return attachment


@router.get("/{candidate_id}/attachments")
async def list_attachments(
    candidate_id: int,
    current_user=Depends(require_access(["hr", "director", "boss"]))
):
    candidate = Candidate.get_by_id(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="候选人不存在")

    attachments = _get_candidate_attachments(candidate_id)
    if attachments is None:
        raise HTTPException(status_code=404, detail="候选人不存在")

    return attachments


@router.delete("/{candidate_id}/attachments/{attachment_index}")
async def delete_attachment(
    candidate_id: int,
    attachment_index: int,
    current_user=Depends(require_access(["hr", "director", "boss"]))
):
    candidate = Candidate.get_by_id(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="候选人不存在")

    attachments = _get_candidate_attachments(candidate_id)
    if attachments is None:
        raise HTTPException(status_code=404, detail="候选人不存在")

    if attachment_index < 0 or attachment_index >= len(attachments):
        raise HTTPException(status_code=404, detail="附件不存在")

    deleted_attachment = attachments[attachment_index]
    attachments.pop(attachment_index)
    _update_candidate_attachments(candidate_id, attachments)

    logger.info(f"附件删除成功: 候选人ID={candidate_id}, 索引={attachment_index}, 文件={deleted_attachment['filename']}")
    return {"message": "附件删除成功", "deleted_attachment": deleted_attachment}


@router.get("/{candidate_id}/attachments/{attachment_index}/file")
async def download_attachment(
    candidate_id: int,
    attachment_index: int,
    request: Request,
    current_user=Depends(require_access(["hr", "director", "boss"]))
):
    candidate = Candidate.get_by_id(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="候选人不存在")

    attachments = _get_candidate_attachments(candidate_id)
    if attachments is None:
        raise HTTPException(status_code=404, detail="候选人不存在")

    if attachment_index < 0 or attachment_index >= len(attachments):
        raise HTTPException(status_code=404, detail="附件不存在")

    attachment = attachments[attachment_index]
    filename = attachment.get("filename", "unknown")
    candidate_dir = os.path.join(attachment_dir, str(candidate_id))

    matched_file = None
    if os.path.exists(candidate_dir):
        for f in os.listdir(candidate_dir):
            if f.endswith(f"_{filename}") or f == filename:
                matched_file = os.path.join(candidate_dir, f)
                break

    if not matched_file or not os.path.exists(matched_file):
        raise HTTPException(status_code=404, detail="附件文件不存在")

    with open(matched_file, "rb") as f:
        file_content = f.read()

    mime_type, _ = mimetypes.guess_type(filename)
    file_size = len(file_content)

    # [ENHANCE-UPLOAD] Range请求支持
    range_header = request.headers.get("range")

    if range_header:
        range_match = re.match(r"bytes=(\d*)-(\d*)", range_header)
        if not range_match:
            raise HTTPException(status_code=416, detail="无效的Range请求头")

        start_str, end_str = range_match.groups()
        start = int(start_str) if start_str else 0
        end = int(end_str) if end_str else file_size - 1

        if start >= file_size or end >= file_size or start > end:
            raise HTTPException(status_code=416, detail="请求的范围无法满足")

        sliced_content = file_content[start:end + 1]

        return StreamingResponse(
            io.BytesIO(sliced_content),
            status_code=206,
            media_type=mime_type or "application/octet-stream",
            headers={
                "Content-Range": f"bytes {start}-{end}/{file_size}",
                "Accept-Ranges": "bytes",
                "Content-Length": str(len(sliced_content)),
                "Content-Disposition": f"attachment; filename=\"{filename}\""
            }
        )

    # 原有逻辑：返回完整文件
    return StreamingResponse(
        io.BytesIO(file_content),
        media_type=mime_type or "application/octet-stream",
        headers={
            "Content-Disposition": f"attachment; filename=\"{filename}\"",
            "Accept-Ranges": "bytes",
            "Content-Length": str(file_size)
        }
    )


# ==================== 分片上传功能 ====================

temp_upload_dir = os.path.join(attachment_dir, "temp")
os.makedirs(temp_upload_dir, exist_ok=True)


@router.post("/{candidate_id}/attachments/init-upload")
async def init_chunked_upload(
    candidate_id: int,
    filename: str = Form(...),
    file_size: int = Form(...),
    total_chunks: int = Form(...),
    current_user=Depends(require_access(["hr", "director", "boss"]))
):
    """初始化分片上传，返回上传ID"""
    candidate = Candidate.get_by_id(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="候选人不存在")
    
    file_extension = os.path.splitext(filename)[1].lower()
    if file_extension not in ALLOWED_ATTACHMENT_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"不支持的文件格式，仅支持: {', '.join(ALLOWED_ATTACHMENT_EXTENSIONS)}")
    
    if file_size > MAX_ATTACHMENT_SIZE:
        raise HTTPException(status_code=400, detail=f"文件大小超过限制（最大{MAX_ATTACHMENT_SIZE // (1024*1024)}MB）")
    
    upload_id = uuid.uuid4().hex
    upload_meta = {
        "upload_id": upload_id,
        "candidate_id": candidate_id,
        "filename": filename,
        "file_size": file_size,
        "total_chunks": total_chunks,
        "uploaded_chunks": [],
        "created_at": datetime.now().isoformat()
    }
    
    meta_path = os.path.join(temp_upload_dir, f"{upload_id}.meta")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(upload_meta, f)
    
    logger.info(f"分片上传初始化: upload_id={upload_id}, filename={filename}, total_chunks={total_chunks}")
    
    return {"upload_id": upload_id}


@router.post("/{candidate_id}/attachments/upload-chunk")
async def upload_chunk(
    candidate_id: int,
    upload_id: str = Form(...),
    chunk_index: int = Form(...),
    chunk: UploadFile = File(...),
    current_user=Depends(require_access(["hr", "director", "boss"]))
):
    """上传单个分片"""
    meta_path = os.path.join(temp_upload_dir, f"{upload_id}.meta")
    
    if not os.path.exists(meta_path):
        raise HTTPException(status_code=404, detail="上传任务不存在或已过期")
    
    with open(meta_path, "r", encoding="utf-8") as f:
        upload_meta = json.load(f)
    
    if upload_meta["candidate_id"] != candidate_id:
        raise HTTPException(status_code=400, detail="候选人ID不匹配")
    
    chunk_path = os.path.join(temp_upload_dir, f"{upload_id}_{chunk_index}.chunk")
    chunk_content = await chunk.read()
    with open(chunk_path, "wb") as f:
        f.write(chunk_content)
    
    if chunk_index not in upload_meta["uploaded_chunks"]:
        upload_meta["uploaded_chunks"].append(chunk_index)
    
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(upload_meta, f)
    
    logger.info(f"分片上传成功: upload_id={upload_id}, chunk_index={chunk_index}, uploaded={len(upload_meta['uploaded_chunks'])}/{upload_meta['total_chunks']}")
    
    return {
        "chunk_index": chunk_index,
        "uploaded_chunks": len(upload_meta["uploaded_chunks"]),
        "total_chunks": upload_meta["total_chunks"]
    }


@router.post("/{candidate_id}/attachments/complete-upload")
async def complete_chunked_upload(
    candidate_id: int,
    upload_id: str = Form(...),
    current_user=Depends(require_access(["hr", "director", "boss"]))
):
    """完成分片上传，合并文件"""
    meta_path = os.path.join(temp_upload_dir, f"{upload_id}.meta")
    
    if not os.path.exists(meta_path):
        raise HTTPException(status_code=404, detail="上传任务不存在或已过期")
    
    with open(meta_path, "r", encoding="utf-8") as f:
        upload_meta = json.load(f)
    
    if upload_meta["candidate_id"] != candidate_id:
        raise HTTPException(status_code=400, detail="候选人ID不匹配")
    
    if len(upload_meta["uploaded_chunks"]) != upload_meta["total_chunks"]:
        raise HTTPException(status_code=400, detail=f"分片未上传完整，已上传{len(upload_meta['uploaded_chunks'])}/{upload_meta['total_chunks']}")
    
    candidate = Candidate.get_by_id(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="候选人不存在")
    
    candidate_dir = os.path.join(attachment_dir, str(candidate_id))
    os.makedirs(candidate_dir, exist_ok=True)
    
    file_uuid = uuid.uuid4().hex[:8]
    safe_filename = f"{file_uuid}_{upload_meta['filename']}"
    final_path = os.path.join(candidate_dir, safe_filename)
    
    total_size = 0
    with open(final_path, "wb") as outfile:
        for i in range(upload_meta["total_chunks"]):
            chunk_path = os.path.join(temp_upload_dir, f"{upload_id}_{i}.chunk")
            if not os.path.exists(chunk_path):
                raise HTTPException(status_code=400, detail=f"分片 {i} 不存在")
            with open(chunk_path, "rb") as infile:
                content = infile.read()
                outfile.write(content)
                total_size += len(content)
    
    for i in range(upload_meta["total_chunks"]):
        chunk_path = os.path.join(temp_upload_dir, f"{upload_id}_{i}.chunk")
        if os.path.exists(chunk_path):
            os.remove(chunk_path)
    os.remove(meta_path)
    
    attachments = _get_candidate_attachments(candidate_id)
    if attachments is None:
        attachments = []
    
    attachment_id = uuid.uuid4().hex
    mime_type, _ = mimetypes.guess_type(upload_meta["filename"])
    
    attachment = {
        "id": attachment_id,
        "filename": upload_meta["filename"],
        "url": f"/api/candidates/{candidate_id}/attachments/{len(attachments)}/file",
        "size": total_size,
        "type": mime_type or "application/octet-stream",
        "uploaded_at": datetime.now().isoformat()
    }
    
    attachments.append(attachment)
    _update_candidate_attachments(candidate_id, attachments)
    
    logger.info(f"分片上传完成: upload_id={upload_id}, filename={upload_meta['filename']}, size={total_size}")
    
    job_title = None
    if candidate.job_id:
        from app.models.job import Job
        job = Job.get_by_id(candidate.job_id)
        if job:
            job_title = job.title
    
    _create_upload_record(
        candidate_id=candidate_id,
        candidate_name=candidate.name,
        job_title=job_title,
        file_name=upload_meta["filename"],
        file_type=mime_type or "application/octet-stream",
        file_size=total_size,
        attachment_index=len(attachments) - 1,
        uploaded_by=current_user.get("email", "unknown")
    )
    
    return {
        "message": "上传完成",
        "filename": upload_meta["filename"],
        "attachment": attachment
    }
