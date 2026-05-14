from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.services.feishu_card_service import feishu_card_service
from app.middleware.auth_middleware import require_access
import logging

router = APIRouter(prefix="/feishu-test", tags=["feishu-test"])
logger = logging.getLogger(__name__)


@router.get("/token")
async def test_token(current_user=Depends(require_access(["admin", "boss"]))):
    result = {
        "success": False,
        "app_id": feishu_card_service.app_id[:8] + "..." if feishu_card_service.app_id else "未配置",
        "app_secret_configured": bool(feishu_card_service.app_secret),
        "access_token": None,
        "error": None
    }
    
    try:
        token = await feishu_card_service.get_access_token()
        if token:
            result["success"] = True
            result["access_token"] = token[:20] + "..."
        else:
            result["error"] = "获取token失败，请检查APP_ID和APP_SECRET"
    except Exception as e:
        result["error"] = str(e)
    
    return result


@router.get("/search-user/{name}")
async def test_search_user(name: str, current_user=Depends(require_access(["admin", "boss"]))):
    result = {
        "success": False,
        "name": name,
        "feishu_open_id": None,
        "error": None
    }
    
    try:
        user_id = await feishu_card_service.search_feishu_user_by_name(name)
        if user_id:
            result["success"] = True
            result["feishu_open_id"] = user_id
        else:
            result["error"] = f"未找到用户 '{name}' 的飞书ID，请检查：1. 用户是否在飞书应用可见范围内 2. 用户姓名是否正确"
    except Exception as e:
        result["error"] = str(e)
    
    return result


@router.post("/send-test-message/{user_id}")
async def test_send_message(user_id: str, current_user=Depends(require_access(["admin", "boss"]))):
    result = {
        "success": False,
        "user_id": user_id,
        "message_id": None,
        "error": None
    }
    
    test_card = {
        "config": {"wide_screen_mode": True},
        "header": {
            "title": {"tag": "plain_text", "content": "🧪 测试消息"},
            "template": "blue"
        },
        "elements": [
            {"tag": "div", "text": {"tag": "lark_md", "content": "这是一条测试消息，如果您收到此消息，说明飞书配置正确！"}}
        ]
    }
    
    try:
        message_id = await feishu_card_service.send_card_to_user(user_id, test_card, "open_id")
        if message_id:
            result["success"] = True
            result["message_id"] = message_id
        else:
            result["error"] = "发送消息失败，请检查用户ID是否正确"
    except Exception as e:
        result["error"] = str(e)
    
    return result


@router.get("/check-config")
async def check_config(current_user=Depends(require_access(["admin", "boss"]))):
    from app.models.db_repository import UserRoleRepo, HrRepo, JobInterviewerRepo

    result = {
        "env_config": {
            "FEISHU_APP_ID": feishu_card_service.app_id[:8] + "..." if feishu_card_service.app_id else "未配置",
            "FEISHU_APP_SECRET": "已配置" if feishu_card_service.app_secret else "未配置",
            "SYSTEM_URL": feishu_card_service.system_url
        },
        "user_roles_feishu_ids": [],
        "hrs_feishu_ids": [],
        "job_interviewers_feishu_ids": []
    }

    try:
        users = await UserRoleRepo.get_all()
        result["user_roles_feishu_ids"] = [
            {"id": u.id, "username": u.username, "display_name": u.display_name, "role": u.role, "feishu_open_id": u.feishu_open_id}
            for u in users
        ]
    except Exception as e:
        result["user_roles_error"] = str(e)

    try:
        hrs = await HrRepo.get_all()
        result["hrs_feishu_ids"] = [
            {"id": h.id, "hr_name": h.hr_name, "feishu_user_id": h.feishu_user_id}
            for h in hrs
        ]
    except Exception as e:
        result["hrs_error"] = str(e)

    try:
        interviewers = await JobInterviewerRepo.get_all()
        result["job_interviewers_feishu_ids"] = [
            {"id": i.id, "interviewer_name": i.interviewer_name, "feishu_user_id": i.feishu_user_id}
            for i in interviewers
        ]
    except Exception as e:
        result["job_interviewers_error"] = str(e)

    return result
