from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from app.services.auth_service import AuthService
from app.middleware.auth_middleware import require_role, require_access

router = APIRouter()
auth_service = AuthService()

class RegisterRequest(BaseModel):
    username: str
    password: str
    role: str = "user"

class LoginRequest(BaseModel):
    username: str
    password: str

class ResetPasswordRequest(BaseModel):
    username: str
    new_password: str

class UpdateDisplayNameRequest(BaseModel):
    display_name: str

@router.post("/register")
async def register(request: RegisterRequest, current_user=Depends(require_role("boss"))):
    valid_roles = ["director", "hr", "user", "boss", "admin"]
    if request.role not in valid_roles:
        raise HTTPException(status_code=400, detail=f"无效的角色。可选角色: {', '.join(valid_roles)}")

    if request.role == "boss" or request.role == "admin":
        raise HTTPException(status_code=400, detail="不能注册BOSS或管理员角色")

    result = await auth_service.register(request.username, request.password, request.role)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["error"])

    return result

@router.post("/login")
async def login(request: LoginRequest):
    result = await auth_service.login(request.username, request.password)
    if not result["success"]:
        raise HTTPException(status_code=401, detail=result["error"])

    return result

@router.get("/users")
async def list_users(current_user=Depends(require_role("boss"))):
    result = await auth_service.list_users()
    return result

@router.post("/reset-password")
async def reset_password(request: ResetPasswordRequest, current_user=Depends(require_role("boss"))):
    result = await auth_service.reset_password(request.username, request.new_password)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["error"])
    return result

@router.delete("/users/{user_id}")
async def delete_user(user_id: int, current_user=Depends(require_role("boss"))):
    result = await auth_service.delete_user(user_id)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["error"])
    return result

@router.put("/users/{user_id}/display-name")
async def update_display_name(user_id: int, request: UpdateDisplayNameRequest, current_user=Depends(require_role("boss"))):
    result = await auth_service.update_display_name(user_id, request.display_name)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["error"])
    return result
