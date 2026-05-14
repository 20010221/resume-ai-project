from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, Request
from fastapi.responses import StreamingResponse
from app.models.db_repository import CandidateRepo, JobRepo, UploadRecordRepo
from app.models.candidate import CandidateModel
from app.middleware.auth_middleware import require_access
import os
import logging
import uuid
import mimetypes
import io
import re

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter()

attachment_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), "database", "attachments")
os.makedirs(attachment_dir, exist_ok=True)

ALLOWED_ATTACHMENT_EXTENSIONS = {'.pdf', '.mov', '.mp4', '.jpg', '.jpeg', '.png', '.gif', '.webp', '.zip', '.avi', '.mkv', '.webm', '.wmv'}
MAX_ATTACHMENT_SIZE = 1 * 1024 * 1024 * 1024


async def _get_candidate_attachments(candidate_id: int):
    candidate = await CandidateRepo.get_by_id(candidate_id)
    if not candidate:
        return None
    return candidate.attachments or []


async def _update_candidate_attachments(candidate_id: int, attachments: list):
    await CandidateRepo.update_attachments(candidate_id, attachments)
    candidate = await CandidateRepo.get_by_id(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="候选人不存在")
    return candidate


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


async def _create_upload_record(candidate_id: int, candidate_name: str, job_title: str,
                          file_name: str, file_type: str, file_size: int,
                          attachment_index: int, uploaded_by: str):
    record = {
        "candidate_id": candidate_id,
        "file_name": file_name,
        "file_type": file_type,
        "file_size": file_size,
    }
    return await UploadRecordRepo.create(record)


@router.get("/upload-records")
async def get_upload_records(
    page: int = 1,
    page_size: int = 10,
    current_user=Depends(require_access(["hr", "director", "boss"]))
):
    from datetime import datetime, timezone
    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
    all_records = await UploadRecordRepo.get_today(today_start)
    total = len(all_records)
    start = (page - 1) * page_size
    end = start + page_size
    items = []
    for row in all_records[start:end]:
        record = row[0] if hasattr(row, '__getitem__') and not isinstance(row, dict) else row
        items.append({
            "id": record.id,
            "candidate_id": record.candidate_id,
            "file_name": record.file_name,
            "file_type": record.file_type,
            "file_size": record.file_size,
            "created_at": record.created_at.isoformat() if record.created_at else None
        })
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size
    }


@router.post("/upload-records")
async def create_upload_record(
    candidate_id: int,
    file_name: str,
    file_type: str = None,
    file_size: int = None,
    attachment_index: int = None,
    current_user=Depends(require_access(["hr", "director", "boss"]))
):
    candidate = await CandidateRepo.get_by_id(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="候选人不存在")

    candidate_name = candidate.name
    job_title = None
    if candidate.job_id:
        job = await JobRepo.get_by_id(candidate.job_id)
        if job:
            job_title = job.title

    record = await _create_upload_record(
        candidate_id=candidate_id,
        candidate_name=candidate_name,
        job_title=job_title,
        file_name=file_name,
        file_type=file_type,
        file_size=file_size,
        attachment_index=attachment_index,
        uploaded_by=current_user.get("email", "unknown")
    )
    return {"id": record.id, "file_name": record.file_name}


@router.delete("/upload-records")
async def clear_upload_records(
    current_user=Depends(require_access(["hr", "director", "boss"]))
):
    await UploadRecordRepo.delete_all()
    return {"message": "上传记录已清除"}


@router.post("/{candidate_id}/attachments")
async def upload_attachment(
    candidate_id: int,
    file: UploadFile = File(...),
    current_user=Depends(require_access(["hr", "director", "boss"]))
):
    candidate = await CandidateRepo.get_by_id(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="候选人不存在")

    file_extension = os.path.splitext(file.filename)[1].lower()
    if file_extension not in ALLOWED_ATTACHMENT_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"不支持的文件格式，仅支持: {', '.join(ALLOWED_ATTACHMENT_EXTENSIONS)}")

    content = await file.read()
    if len(content) > MAX_ATTACHMENT_SIZE:
        raise HTTPException(status_code=400, detail=f"文件大小超过限制（最大{MAX_ATTACHMENT_SIZE // (1024*1024)}MB）")

    attachments = await _get_candidate_attachments(candidate_id)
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
    await _update_candidate_attachments(candidate_id, attachments)

    logger.info(f"附件上传成功: 候选人ID={candidate_id}, 文件={file.filename}, 大小={file_size}")

    job_title = None
    if candidate.job_id:
        job = await JobRepo.get_by_id(candidate.job_id)
        if job:
            job_title = job.title
    await _create_upload_record(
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
    candidate = await CandidateRepo.get_by_id(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="候选人不存在")

    attachments = await _get_candidate_attachments(candidate_id)
    if attachments is None:
        raise HTTPException(status_code=404, detail="候选人不存在")

    return attachments


@router.delete("/{candidate_id}/attachments/{attachment_index}")
async def delete_attachment(
    candidate_id: int,
    attachment_index: int,
    current_user=Depends(require_access(["hr", "director", "boss"]))
):
    candidate = await CandidateRepo.get_by_id(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="候选人不存在")

    attachments = await _get_candidate_attachments(candidate_id)
    if attachments is None:
        raise HTTPException(status_code=404, detail="候选人不存在")

    if attachment_index < 0 or attachment_index >= len(attachments):
        raise HTTPException(status_code=404, detail="附件不存在")

    deleted_attachment = attachments[attachment_index]
    attachments.pop(attachment_index)
    await _update_candidate_attachments(candidate_id, attachments)

    logger.info(f"附件删除成功: 候选人ID={candidate_id}, 索引={attachment_index}, 文件={deleted_attachment['filename']}")
    return {"message": "附件删除成功", "deleted_attachment": deleted_attachment}


@router.get("/{candidate_id}/attachments/{attachment_index}/file")
async def download_attachment(
    candidate_id: int,
    attachment_index: int,
    request: Request,
    current_user=Depends(require_access(["hr", "director", "boss"]))
):
    candidate = await CandidateRepo.get_by_id(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="候选人不存在")

    attachments = await _get_candidate_attachments(candidate_id)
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

    return StreamingResponse(
        io.BytesIO(file_content),
        media_type=mime_type or "application/octet-stream",
        headers={
            "Content-Disposition": f"attachment; filename=\"{filename}\"",
            "Accept-Ranges": "bytes",
            "Content-Length": str(file_size)
        }
    )
