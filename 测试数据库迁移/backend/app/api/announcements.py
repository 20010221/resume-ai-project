from fastapi import APIRouter, HTTPException, Depends
from typing import List, Optional
from datetime import datetime
from app.models.db_repository import AnnouncementRepo, CandidateRepo, InterviewRepo
from app.models.announcement import AnnouncementModel
from app.schemas.announcement import AnnouncementCreate, AnnouncementUpdate, AnnouncementResponse
from app.websocket_manager import manager
from app.middleware.auth_middleware import require_access
from app.services.webhook_service import webhook_service
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


def _ann_to_dict(a: AnnouncementModel) -> dict:
    return {
        "id": a.id,
        "title": a.title,
        "content": a.content,
        "target_roles": a.target_roles,
        "publish_time": a.publish_time.isoformat() if a.publish_time else None,
        "is_active": a.is_active,
        "created_by": a.created_by,
        "created_at": a.created_at.isoformat() if a.created_at else None,
        "updated_at": a.updated_at.isoformat() if a.updated_at else None,
    }


@router.get("/", response_model=List[AnnouncementResponse])
async def list_announcements(current_user=Depends(require_access(["hr", "director", "boss"]))):
    announcements = await AnnouncementRepo.get_all()
    return [_ann_to_dict(a) for a in announcements]


@router.get("/active", response_model=List[AnnouncementResponse])
async def list_active_announcements(current_user=Depends(require_access(["hr", "director", "boss"]))):
    user_id = current_user.get("user_id", "")
    announcements = await AnnouncementRepo.get_active()
    read_ids = await AnnouncementRepo.get_read_ids(user_id)
    result = []
    for ann in announcements:
        ann_dict = _ann_to_dict(ann)
        ann_dict["is_read"] = ann.id in read_ids
        result.append(ann_dict)
    return result


@router.get("/unread-count")
async def get_unread_count(current_user=Depends(require_access(["hr", "director", "boss"]))):
    user_id = current_user.get("user_id", "")
    all_active = await AnnouncementRepo.get_active()
    read_ids = await AnnouncementRepo.get_read_ids(user_id)
    count = len([a for a in all_active if a.id not in read_ids])
    return {"unread_count": count}


@router.get("/unread", response_model=List[AnnouncementResponse])
async def list_unread_announcements(current_user=Depends(require_access(["hr", "director", "boss"]))):
    user_id = current_user.get("user_id", "")
    all_active = await AnnouncementRepo.get_active()
    read_ids = await AnnouncementRepo.get_read_ids(user_id)
    unread = [a for a in all_active if a.id not in read_ids]
    return [_ann_to_dict(a) for a in unread]


@router.get("/todo")
async def get_todo_items(current_user=Depends(require_access(["hr", "director", "boss"]))):
    role = current_user.get("role", "")
    user_id = current_user.get("user_id", "")
    display_name = current_user.get("display_name", "")

    todo_items = {
        "announcements": [],
        "pending_approvals": 0,
        "interview_stats": {},
        "user_role": role,
        "unread_announcements": 0,
        "personal_reminders": []
    }

    try:
        all_active = await AnnouncementRepo.get_active()
        todo_items["announcements"] = [_ann_to_dict(a) for a in all_active[:5]]
        read_ids = await AnnouncementRepo.get_read_ids(user_id)
        unread_count = len([a for a in all_active if a.id not in read_ids])
        todo_items["unread_announcements"] = unread_count
        todo_items["new_announcements"] = unread_count
    except Exception as e:
        logger.error(f"获取公告失败: {e}")

    try:
        if role == "hr":
            pending_hr = await InterviewRepo.get_by_approval_status("pending_hr")
            matched_hr = [i for i in pending_hr if i.hr_name == display_name] if display_name else pending_hr
            todo_items["pending_approvals"] = len(matched_hr)
            if matched_hr:
                todo_items["personal_reminders"].append({
                    "type": "approval",
                    "message": f"您有{len(matched_hr)}项面试待HR审批",
                    "count": len(matched_hr),
                    "link": "/interviews"
                })
        elif role == "director":
            pending_interviewer = await InterviewRepo.get_by_approval_status("pending_interviewer")
            matched_interviewer = [i for i in pending_interviewer if display_name and display_name in (i.interviewer or "")] if display_name else pending_interviewer
            todo_items["pending_approvals"] = len(matched_interviewer)
            if matched_interviewer:
                todo_items["personal_reminders"].append({
                    "type": "approval",
                    "message": f"您有{len(matched_interviewer)}项面试待面试官审批",
                    "count": len(matched_interviewer),
                    "link": "/interviews"
                })
        elif role in ("boss", "admin"):
            pending_boss = await InterviewRepo.get_by_approval_status("pending_boss")
            todo_items["pending_approvals"] = len(pending_boss)
            if pending_boss:
                todo_items["personal_reminders"].append({
                    "type": "approval",
                    "message": f"您有{len(pending_boss)}项面试待最终审批",
                    "count": len(pending_boss),
                    "link": "/interviews"
                })
    except Exception as e:
        logger.error(f"获取审批信息失败: {e}")

    try:
        stats = await CandidateRepo.get_stats()
        todo_items["interview_stats"] = {
            "total_candidates": stats.get("total", 0),
            "pending_screening": stats.get("pending", 0),
            "passed_initial": stats.get("passed_initial", 0),
            "interview_scheduled": stats.get("interview_scheduled", 0),
            "interviewing": stats.get("interviewing", 0),
            "pending_hr_approval": stats.get("pending_hr_approval", 0),
            "pending_director_approval": stats.get("pending_director_approval", 0),
            "pending_boss_approval": stats.get("pending_boss_approval", 0),
            "passed_interview": stats.get("passed_interview", 0),
            "failed_interview": stats.get("failed_interview", 0),
            "rejected": stats.get("rejected", 0)
        }
    except Exception as e:
        logger.error(f"获取面试统计失败: {e}")
        todo_items["interview_stats"] = {}

    return todo_items


@router.post("/{announcement_id}/read")
async def mark_announcement_read(announcement_id: int, current_user=Depends(require_access(["hr", "director", "boss"]))):
    user_id = current_user.get("user_id", "")
    announcement = await AnnouncementRepo.get_by_id(announcement_id)
    if not announcement:
        raise HTTPException(status_code=404, detail="公告不存在")
    await AnnouncementRepo.mark_read(announcement_id, user_id)
    return {"message": "已标记为已读"}


@router.get("/{announcement_id}", response_model=AnnouncementResponse)
async def get_announcement(announcement_id: int, current_user=Depends(require_access(["hr", "director", "boss"]))):
    announcement = await AnnouncementRepo.get_by_id(announcement_id)
    if not announcement:
        raise HTTPException(status_code=404, detail="公告不存在")
    return _ann_to_dict(announcement)


@router.post("/", response_model=AnnouncementResponse)
async def create_announcement(request: AnnouncementCreate, current_user=Depends(require_access(["hr", "director", "boss"]))):
    created_by = current_user.get("display_name") or current_user.get("username", "系统")

    publish_time = request.publish_time
    if not publish_time:
        publish_time = datetime.now()

    data = {
        "title": request.title,
        "content": request.content,
        "target_roles": request.target_roles or [],
        "publish_time": publish_time.isoformat() if hasattr(publish_time, 'isoformat') else publish_time,
        "created_by": created_by
    }

    announcement = await AnnouncementRepo.create(data)
    if not announcement:
        raise HTTPException(status_code=500, detail="创建公告失败")

    await manager.broadcast("announcement_created", {
        "id": announcement.id,
        "title": announcement.title,
        "target_roles": announcement.target_roles,
        "created_by": announcement.created_by
    })

    target_roles = request.target_roles or []
    if not target_roles or "hr" in target_roles:
        try:
            message = f"📢 新公告发布\n标题：{request.title}\n发布人：{created_by}\n请及时查看"
            await webhook_service.send_feishu_text(message)
        except Exception as webhook_error:
            logger.warning(f"公告发布群通知发送失败: {webhook_error}")

    return _ann_to_dict(announcement)


@router.put("/{announcement_id}", response_model=AnnouncementResponse)
async def update_announcement(announcement_id: int, request: AnnouncementUpdate, current_user=Depends(require_access(["hr", "director", "boss"]))):
    announcement = await AnnouncementRepo.get_by_id(announcement_id)
    if not announcement:
        raise HTTPException(status_code=404, detail="公告不存在")

    data = {}
    if request.title is not None:
        data["title"] = request.title
    if request.content is not None:
        data["content"] = request.content
    if request.target_roles is not None:
        data["target_roles"] = request.target_roles
    if request.publish_time is not None:
        data["publish_time"] = request.publish_time.isoformat() if hasattr(request.publish_time, 'isoformat') else request.publish_time
    if request.is_active is not None:
        data["is_active"] = request.is_active

    updated_announcement = await AnnouncementRepo.update(announcement_id, data)
    if not updated_announcement:
        raise HTTPException(status_code=500, detail="更新公告失败")

    await manager.broadcast("announcement_updated", {
        "id": updated_announcement.id,
        "title": updated_announcement.title
    })

    return _ann_to_dict(updated_announcement)


@router.delete("/{announcement_id}")
async def delete_announcement(announcement_id: int, current_user=Depends(require_access(["hr", "director", "boss"]))):
    announcement = await AnnouncementRepo.get_by_id(announcement_id)
    if not announcement:
        raise HTTPException(status_code=404, detail="公告不存在")

    await AnnouncementRepo.update(announcement_id, {"is_active": False})
    await manager.broadcast("announcement_deleted", {"id": announcement_id})

    return {"message": "公告已删除（软删除）"}
