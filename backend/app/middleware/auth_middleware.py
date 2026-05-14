from fastapi import Request, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.services.auth_service import AuthService
import logging

logger = logging.getLogger(__name__)

security = HTTPBearer(auto_error=False)

auth_service = AuthService()

async def get_current_user(request: Request):
    """获取当前用户"""
    credentials: HTTPAuthorizationCredentials = await security(request)
    
    if not credentials:
        logger.error("No Authorization header provided")
        raise HTTPException(status_code=401, detail="未提供认证信息，请登录")
    
    token = credentials.credentials
    if not token:
        logger.error("No token in Authorization header")
        raise HTTPException(status_code=401, detail="认证令牌无效")
    
    verification = auth_service.verify_token(token)
    if not verification["valid"]:
        logger.error(f"Token verification failed: {verification.get('error', 'unknown')}")
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    
    return verification["payload"]

def require_role(required_role: str):
    """权限装饰器（单个角色）"""
    async def role_checker(request: Request):
        user = await get_current_user(request)
        user_role = user.get("role", "user")

        if user_role in ("boss", "admin"):
            return user

        if user_role != required_role:
            raise HTTPException(status_code=403, detail="权限不足")

        return user

    return role_checker

def require_roles(required_roles: list):
    """权限装饰器（多个角色）"""
    async def role_checker(request: Request):
        user = await get_current_user(request)
        user_role = user.get("role", "user")

        if user_role in ("boss", "admin"):
            return user

        if user_role not in required_roles:
            raise HTTPException(status_code=403, detail="权限不足")

        return user

    return role_checker

def require_access(allowed_roles: list):
    """权限装饰器（BOSS和管理员拥有所有权限）"""
    async def access_checker(request: Request):
        user = await get_current_user(request)
        user_role = user.get("role", "user")

        if user_role in ("boss", "admin"):
            return user

        if user_role not in allowed_roles:
            raise HTTPException(status_code=403, detail="权限不足")

        return user

    return access_checker

def can_view_compensation(user_role: str) -> bool:
    """检查用户是否有权限查看待遇信息"""
    return user_role in ("boss", "admin", "director")
