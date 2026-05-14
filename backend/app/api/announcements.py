from fastapi import APIRouter, HTTPException, Depends
from typing import List, Optional
from datetime import datetime
from app.models.announcement import Announcement
from app.models.candidate import Candidate
from app.models.interview import Interview
from app.schemas.announcement import AnnouncementCreate, AnnouncementUpdate, AnnouncementResponse
from app.websocket_manager import manager
from app.middleware.auth_middleware import require_access
from app.services.webhook_service import webhook_service
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/", response_model=List[AnnouncementResponse])
async def list_announcements(current_user=Depends(require_access(["hr", "director", "boss", "user", "admin"]))):
    role = current_user.get("role", "")
    if role in ("boss", "admin"):
        announcements = Announcement.get_all()
    else:
        announcements = Announcement.get_by_role(role)
    return [ann.to_dict() for ann in announcements]


@router.get("/active", response_model=List[AnnouncementResponse])
async def list_active_announcements(current_user=Depends(require_access(["hr", "director", "boss", "user", "admin"]))):
    role = current_user.get("role", "")
    user_id = current_user.get("user_id", "")
    if role in ("boss", "admin"):
        announcements = Announcement.get_active_announcements()
    else:
        announcements = Announcement.get_by_role(role)
    result = []
    announcement_ids = [ann.id for ann in announcements]
    read_status = Announcement.get_read_status_for_user(announcement_ids, user_id)
    for ann in announcements:
        ann_dict = ann.to_dict()
        ann_dict["is_read"] = ann.id in read_status
        ann_dict["read_at"] = read_status.get(ann.id)
        result.append(ann_dict)
    return result


@router.get("/unread-count")
async def get_unread_count(current_user=Depends(require_access(["hr", "director", "boss", "user", "admin"]))):
    role = current_user.get("role", "")
    user_id = current_user.get("user_id", "")
    count = Announcement.get_unread_count(user_id, role)
    return {"unread_count": count}


@router.get("/unread", response_model=List[AnnouncementResponse])
async def list_unread_announcements(current_user=Depends(require_access(["hr", "director", "boss", "user", "admin"]))):
    role = current_user.get("role", "")
    user_id = current_user.get("user_id", "")
    announcements = Announcement.get_unread_announcements(user_id, role)
    return [ann.to_dict() for ann in announcements]


@router.get("/todo")
async def get_todo_items(current_user=Depends(require_access(["hr", "director", "boss", "user", "admin"]))):
    role = current_user.get("role", "")
    user_id = current_user.get("user_id", "")
    todo_items = {
        "announcements": [],
        "pending_approvals": 0,
        "interview_stats": {},
        "user_role": role,
        "unread_announcements": 0,
        "personal_reminders": []
    }

    display_name = current_user.get("display_name", "")

    announcements = Announcement.get_by_role(role) if role not in ("boss", "admin") else Announcement.get_active_announcements()
    todo_items["announcements"] = [ann.to_dict() for ann in announcements[:5]]

    try:
        unread_count = Announcement.get_unread_count(user_id, role)
        todo_items["unread_announcements"] = unread_count
        todo_items["new_announcements"] = unread_count
    except Exception as e:
        logger.error(f"获取未读公告数量失败: {e}")

    if role == "hr":
        pending_hr = Interview.get_by_approval_status("pending_hr")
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
        pending_interviewer = Interview.get_by_approval_status("pending_interviewer")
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
        pending_boss = Interview.get_by_approval_status("pending_boss")
        todo_items["pending_approvals"] = len(pending_boss)
        if pending_boss:
            todo_items["personal_reminders"].append({
                "type": "approval",
                "message": f"您有{len(pending_boss)}项面试待最终审批",
                "count": len(pending_boss),
                "link": "/interviews"
            })

    try:
        stats = Candidate.get_stats()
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
async def mark_announcement_read(announcement_id: int, current_user=Depends(require_access(["hr", "director", "boss", "user", "admin"]))):
    user_id = current_user.get("user_id", "")
    announcement = Announcement.get_by_id(announcement_id)
    if not announcement:
        raise HTTPException(status_code=404, detail="公告不存在")
    success = Announcement.mark_as_read(announcement_id, user_id)
    if not success:
        raise HTTPException(status_code=500, detail="标记已读失败")
    return {"message": "已标记为已读"}


@router.get("/{announcement_id}", response_model=AnnouncementResponse)
async def get_announcement(announcement_id: int, current_user=Depends(require_access(["hr", "director", "boss", "user", "admin"]))):
    announcement = Announcement.get_by_id(announcement_id)
    if not announcement:
        raise HTTPException(status_code=404, detail="公告不存在")
    return announcement.to_dict()


@router.post("/", response_model=AnnouncementResponse)
async def create_announcement(request: AnnouncementCreate, current_user=Depends(require_access(["hr", "director", "boss", "user", "admin"]))):
    created_by = current_user.get("display_name") or current_user.get("username", "系统")

    publish_time = request.publish_time
    if not publish_time:
        publish_time = datetime.now()

    data = {
        "title": request.title,
        "content": request.content,
        "target_roles": request.target_roles or [],
        "publish_time": publish_time.isoformat(),
        "created_by": created_by
    }

    announcement = Announcement.create(data)
    if not announcement:
        raise HTTPException(status_code=500, detail="创建公告失败")

    await manager.broadcast("announcement_created", {
        "id": announcement.id,
        "title": announcement.title,
        "target_roles": announcement.target_roles,
        "created_by": announcement.created_by
    })
    logger.info(f"公告创建成功: id={announcement.id}, title={announcement.title}, target_roles={announcement.target_roles}")
    logger.info(f"WebSocket 广播: announcement_created, 当前连接数: {len(manager.active_connections)}")

    target_roles = request.target_roles or []
    should_notify = not target_roles or len(target_roles) == 0 or "hr" in target_roles
    if should_notify:
        try:
            message = f"📢 新公告发布\n标题：{request.title}\n发布人：{created_by}\n请及时查看"
            await webhook_service.send_feishu_text(message)
            logger.info(f"公告飞书通知发送成功: title={request.title}")
        except Exception as webhook_error:
            logger.warning(f"公告发布群通知发送失败: {webhook_error}")

    return announcement.to_dict()


@router.put("/{announcement_id}", response_model=AnnouncementResponse)
async def update_announcement(announcement_id: int, request: AnnouncementUpdate, current_user=Depends(require_access(["hr", "director", "boss", "user", "admin"]))):
    announcement = Announcement.get_by_id(announcement_id)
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
        data["publish_time"] = request.publish_time.isoformat()
    if request.is_active is not None:
        data["is_active"] = request.is_active

    updated_announcement = Announcement.update(announcement_id, data)
    if not updated_announcement:
        raise HTTPException(status_code=500, detail="更新公告失败")

    await manager.broadcast("announcement_updated", {
        "id": updated_announcement.id,
        "title": updated_announcement.title
    })

    return updated_announcement.to_dict()


@router.delete("/{announcement_id}")
async def delete_announcement(announcement_id: int, current_user=Depends(require_access(["hr", "director", "boss", "user", "admin"]))):
    announcement = Announcement.get_by_id(announcement_id)
    if not announcement:
        raise HTTPException(status_code=404, detail="公告不存在")

    success = Announcement.delete(announcement_id)
    if not success:
        raise HTTPException(status_code=500, detail="删除公告失败")

    await manager.broadcast("announcement_deleted", {"id": announcement_id})

    return {"message": "公告已删除（软删除）"}
