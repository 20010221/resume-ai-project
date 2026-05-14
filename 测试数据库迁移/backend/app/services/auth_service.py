from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.user_role import UserRole
from app.database import AsyncSessionLocal
import hashlib
import binascii
import jwt
import os
import uuid
import re
from datetime import datetime, timedelta

class AuthService:
    def __init__(self):
        self.jwt_secret = os.getenv("JWT_SECRET", "your-secret-key")

    def _hash_password(self, password: str, salt=None):
        if salt is None:
            salt = os.urandom(16)
        pwd_hash = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100000)
        return binascii.hexlify(pwd_hash).decode("utf-8"), binascii.hexlify(salt).decode("utf-8")

    def _verify_password(self, password: str, stored_hash: str, salt_hex: str) -> bool:
        salt = binascii.unhexlify(salt_hex.encode("utf-8"))
        pwd_hash, _ = self._hash_password(password, salt)
        return pwd_hash == stored_hash

    def _validate_username(self, username: str) -> tuple:
        if not username:
            return False, "用户名不能为空"
        if len(username) < 3:
            return False, "用户名至少3个字符"
        if len(username) > 20:
            return False, "用户名最多20个字符"
        if not re.match(r'^[a-zA-Z0-9_]+$', username):
            return False, "用户名只能包含字母、数字和下划线"
        return True, None

    async def register(self, username: str, password: str, role: str) -> dict:
        try:
            is_valid, error_msg = self._validate_username(username)
            if not is_valid:
                return {"success": False, "error": error_msg}

            username_lower = username.lower()
            user_id = str(uuid.uuid4())

            async with AsyncSessionLocal() as session:
                existing = await session.execute(
                    select(UserRole).where(UserRole.username == username_lower)
                )
                if existing.scalars().first():
                    return {"success": False, "error": "用户名已存在"}

                password_hash, password_salt = self._hash_password(password)
                email = f"{username_lower}@local.internal"

                new_user = UserRole(
                    user_id=user_id,
                    username=username_lower,
                    email=email,
                    role=role,
                    password_hash=password_hash,
                    password_salt=password_salt
                )
                session.add(new_user)
                await session.commit()
                await session.refresh(new_user)

                return {
                    "success": True,
                    "id": new_user.id,
                    "user_id": user_id,
                    "username": username_lower,
                    "role": role,
                    "created_at": new_user.created_at.isoformat() if new_user.created_at else None
                }
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def login(self, username: str, password: str) -> dict:
        try:
            username_lower = username.lower()

            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(UserRole).where(UserRole.username == username_lower)
                )
                user = result.scalars().first()

                if not user:
                    return {"success": False, "error": "用户名或密码错误"}

                if not user.password_hash or not user.password_salt:
                    return {"success": False, "error": "用户名或密码错误"}

                if not self._verify_password(password, user.password_hash, user.password_salt):
                    return {"success": False, "error": "用户名或密码错误"}

                display_name = user.display_name or username_lower
                token = self._generate_token(user.user_id, username_lower, user.role, display_name)

                return {
                    "success": True,
                    "token": token,
                    "user_id": user.user_id,
                    "username": username_lower,
                    "role": user.role,
                    "display_name": display_name
                }
        except Exception as e:
            return {"success": False, "error": "用户名或密码错误"}

    def _generate_token(self, user_id: str, username: str, role: str, display_name: str = None) -> str:
        payload = {
            "user_id": user_id,
            "username": username,
            "role": role,
            "display_name": display_name or username,
            "exp": datetime.utcnow() + timedelta(days=7)
        }
        return jwt.encode(payload, self.jwt_secret, algorithm="HS256")

    def verify_token(self, token: str) -> dict:
        try:
            payload = jwt.decode(token, self.jwt_secret, algorithms=["HS256"])
            return {"valid": True, "payload": payload}
        except jwt.ExpiredSignatureError:
            return {"valid": False, "error": "Token expired"}
        except jwt.InvalidTokenError:
            return {"valid": False, "error": "Invalid token"}

    async def get_user_role(self, user_id: str) -> str:
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(UserRole.role).where(UserRole.user_id == user_id)
                )
                role = result.scalars().first()
                return role or "user"
        except Exception:
            return "user"

    async def list_users(self) -> dict:
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(select(UserRole))
                users = result.scalars().all()

                role_priority = {
                    "boss": 0,
                    "admin": 0,
                    "director": 1,
                    "hr": 2,
                    "user": 3
                }

                user_list = []
                for u in users:
                    user_list.append({
                        "id": u.id,
                        "user_id": u.user_id,
                        "username": u.username,
                        "email": u.email,
                        "role": u.role,
                        "created_at": u.created_at.isoformat() if u.created_at else None,
                        "display_name": u.display_name
                    })

                user_list.sort(key=lambda x: role_priority.get(x.get("role", "user"), 99))

                return {"success": True, "users": user_list}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def reset_password(self, username: str, new_password: str = None) -> dict:
        try:
            if not new_password or len(new_password) < 6:
                return {"success": False, "error": "密码长度至少6位"}

            username_lower = username.lower()

            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(UserRole).where(UserRole.username == username_lower)
                )
                user = result.scalars().first()

                if not user:
                    return {"success": False, "error": "用户不存在"}

                password_hash, password_salt = self._hash_password(new_password)
                user.password_hash = password_hash
                user.password_salt = password_salt
                await session.commit()

                return {
                    "success": True,
                    "message": "密码重置成功",
                    "username": username_lower,
                    "new_password": new_password
                }
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def delete_user(self, user_id: int) -> dict:
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(UserRole).where(UserRole.id == user_id)
                )
                user = result.scalars().first()

                if not user:
                    return {"success": False, "error": "用户不存在"}

                username = user.username or "unknown"
                await session.delete(user)
                await session.commit()

                return {"success": True, "message": f"用户 {username} 删除成功"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def update_display_name(self, user_id: int, display_name: str) -> dict:
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(UserRole).where(UserRole.id == user_id)
                )
                user = result.scalars().first()

                if not user:
                    return {"success": False, "error": "用户不存在"}

                username = user.username or "unknown"
                user.display_name = display_name
                await session.commit()

                return {
                    "success": True,
                    "message": f"用户 {username} 的持有人姓名已更新为 {display_name}",
                    "user_id": user_id,
                    "display_name": display_name
                }
        except Exception as e:
            return {"success": False, "error": str(e)}
