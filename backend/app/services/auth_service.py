from app.database import get_supabase
import hashlib
import binascii
import jwt
import os
import uuid
import re
from datetime import datetime, timedelta

class AuthService:
    def __init__(self):
        self.supabase = get_supabase()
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
            print(f"[DEBUG] Starting registration for username: {username}, role: {role}")
            
            is_valid, error_msg = self._validate_username(username)
            if not is_valid:
                return {"success": False, "error": error_msg}
            
            username_lower = username.lower()
            
            existing = self.supabase.table("user_roles").select("id").eq("username", username_lower).execute()
            if existing.data:
                return {"success": False, "error": "用户名已存在"}
            
            email = f"{username_lower}@local.internal"
            print(f"[DEBUG] Generated internal email: {email}")
            
            auth_response = self.supabase.auth.sign_up(
                {
                    "email": email,
                    "password": password
                }
            )
            print(f"[DEBUG] Auth response received")

            user_id = auth_response.user.id
            print(f"[DEBUG] User ID: {user_id}")

            try:
                self.supabase.auth.admin.update_user_by_id(
                    user_id,
                    {"email_confirm": True}
                )
                print(f"[DEBUG] User auto-confirmed")
            except Exception as confirm_error:
                print(f"[WARNING] Auto-confirm failed (may already be disabled): {confirm_error}")

            insert_response = self.supabase.table("user_roles").insert({
                "user_id": user_id,
                "username": username_lower,
                "email": email,
                "role": role
            }).execute()
            print(f"[DEBUG] Role inserted successfully: {insert_response.data}")

            new_record = insert_response.data[0] if insert_response.data else {}

            return {
                "success": True,
                "id": new_record.get("id"),
                "user_id": user_id,
                "username": username_lower,
                "role": role,
                "created_at": new_record.get("created_at")
            }
        except Exception as e:
            print(f"[ERROR] Registration failed: {str(e)}")
            import traceback
            traceback.print_exc()
            return {
                "success": False,
                "error": str(e)
            }

    async def login(self, username: str, password: str) -> dict:
        try:
            username_lower = username.lower()
            print(f"[DEBUG] Login attempt for username: {username_lower}")
            
            user_response = self.supabase.table("user_roles").select("user_id, email, role, display_name").eq("username", username_lower).execute()
            
            if not user_response.data:
                print(f"[DEBUG] Username not found: {username_lower}")
                return {
                    "success": False,
                    "error": "用户名或密码错误"
                }
            
            user_data = user_response.data[0]
            email = user_data["email"]
            print(f"[DEBUG] Found user with email: {email}")

            auth_response = self.supabase.auth.sign_in_with_password(
                {
                    "email": email,
                    "password": password
                }
            )

            user_id = auth_response.user.id
            role = user_data["role"]
            display_name = user_data.get("display_name") or username_lower

            token = self._generate_token(user_id, username_lower, role, display_name)

            return {
                "success": True,
                "token": token,
                "user_id": user_id,
                "username": username_lower,
                "role": role,
                "display_name": display_name
            }
        except Exception as e:
            print(f"[ERROR] Login failed: {str(e)}")
            return {
                "success": False,
                "error": "用户名或密码错误"
            }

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
            return {
                "valid": True,
                "payload": payload
            }
        except jwt.ExpiredSignatureError:
            return {
                "valid": False,
                "error": "Token expired"
            }
        except jwt.InvalidTokenError:
            return {
                "valid": False,
                "error": "Invalid token"
            }

    def get_user_role(self, user_id: str) -> str:
        try:
            response = self.supabase.table("user_roles").select("role").eq("user_id", user_id).execute()
            if response.data:
                return response.data[0]["role"]
            return "user"
        except Exception:
            return "user"

    def list_users(self) -> dict:
        try:
            response = self.supabase.table("user_roles").select("id, user_id, username, email, role, created_at, display_name").execute()
            users = response.data or []
            
            role_priority = {
                "boss": 0,
                "admin": 0,
                "director": 1,
                "hr": 2,
                "user": 3
            }
            
            users.sort(key=lambda x: role_priority.get(x.get("role", "user"), 99))
            
            return {
                "success": True,
                "users": users
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }

    def reset_password(self, username: str, new_password: str = None) -> dict:
        try:
            print(f"[DEBUG] reset_password called for username: {username}")

            if not new_password or len(new_password) < 6:
                return {
                    "success": False,
                    "error": "密码长度至少6位"
                }

            username_lower = username.lower()
            user_response = self.supabase.table("user_roles").select("user_id, username").eq("username", username_lower).execute()
            print(f"[DEBUG] user_response: {user_response.data}")

            if not user_response.data:
                return {
                    "success": False,
                    "error": "用户不存在"
                }

            user_id = user_response.data[0]["user_id"]
            print(f"[DEBUG] Using provided password for user_id: {user_id}")

            try:
                print(f"[DEBUG] Trying Supabase SDK method...")
                self.supabase.auth.admin.update_user_by_id(
                    user_id,
                    {"password": new_password}
                )
                print(f"[DEBUG] SDK method succeeded")
                return {
                    "success": True,
                    "message": "密码重置成功",
                    "username": username_lower,
                    "new_password": new_password
                }
            except Exception as sdk_error:
                print(f"[DEBUG] SDK method failed: {sdk_error}, trying httpx with HTTP/2...")
                
                import httpx
                url = f"{os.getenv('SUPABASE_URL')}/auth/v1/admin/users/{user_id}"
                headers = {
                    "apikey": os.getenv("SUPABASE_SERVICE_ROLE_KEY"),
                    "Authorization": f"Bearer {os.getenv('SUPABASE_SERVICE_ROLE_KEY')}",
                    "Content-Type": "application/json"
                }
                
                print(f"[DEBUG] httpx PUT to: {url} with HTTP/2")
                client = httpx.Client(http2=True)
                response = client.put(url, headers=headers, json={"password": new_password})
                client.close()
                print(f"[DEBUG] httpx response status: {response.status_code}")
                print(f"[DEBUG] httpx response body: {response.text}")
                
                if response.status_code not in [200, 201]:
                    return {
                        "success": False,
                        "error": f"重置密码失败: {response.text}"
                    }

                return {
                    "success": True,
                    "message": "密码重置成功",
                    "username": username_lower,
                    "new_password": new_password
                }
        except Exception as e:
            print(f"[ERROR] reset_password failed: {str(e)}")
            import traceback
            traceback.print_exc()
            return {
                "success": False,
                "error": str(e)
            }

    def delete_user(self, user_id: int) -> dict:
        try:
            user_record = self.supabase.table("user_roles").select("user_id, username").eq("id", user_id).execute()
            
            if not user_record.data:
                return {
                    "success": False,
                    "error": "用户不存在"
                }
            
            auth_user_id = user_record.data[0]["user_id"]
            username = user_record.data[0].get("username", "unknown")
            
            import httpx
            url = f"{os.getenv('SUPABASE_URL')}/auth/v1/admin/users/{auth_user_id}"
            headers = {
                "apikey": os.getenv("SUPABASE_SERVICE_ROLE_KEY"),
                "Authorization": f"Bearer {os.getenv('SUPABASE_SERVICE_ROLE_KEY')}"
            }
            
            response = httpx.delete(url, headers=headers)
            
            if response.status_code not in [200, 204]:
                return {
                    "success": False,
                    "error": f"删除Auth用户失败: {response.text}"
                }
            
            self.supabase.table("user_roles").delete().eq("id", user_id).execute()
            
            return {
                "success": True,
                "message": f"用户 {username} 删除成功"
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }

    def update_display_name(self, user_id: int, display_name: str) -> dict:
        try:
            user_record = self.supabase.table("user_roles").select("id, username").eq("id", user_id).execute()
            
            if not user_record.data:
                return {
                    "success": False,
                    "error": "用户不存在"
                }
            
            username = user_record.data[0].get("username", "unknown")
            
            self.supabase.table("user_roles").update({"display_name": display_name}).eq("id", user_id).execute()
            
            return {
                "success": True,
                "message": f"用户 {username} 的持有人姓名已更新为 {display_name}",
                "user_id": user_id,
                "display_name": display_name
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
