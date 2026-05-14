import os
import uuid
import logging
from typing import Optional, Dict, Any

from app.services.storage_adapters.base import StorageAdapter

logger = logging.getLogger(__name__)

STORAGE_BUCKET = "resumes"


class SupabaseStorageAdapter(StorageAdapter):

    def __init__(self, supabase_client):
        self.supabase = supabase_client

    def _get_content_type(self, filename: str) -> str:
        ext = os.path.splitext(filename)[1].lower()
        content_types = {
            '.pdf': 'application/pdf',
            '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            '.doc': 'application/msword',
            '.txt': 'text/plain'
        }
        return content_types.get(ext, 'application/octet-stream')

    async def upload(self, file_content: bytes, filename: str, candidate_id: int) -> Dict[str, Any]:
        if not self.supabase:
            logger.error("Supabase client not initialized")
            return {"success": False, "error": "Supabase client not initialized"}

        file_extension = os.path.splitext(filename)[1].lower()
        safe_filename = f"{uuid.uuid4().hex[:8]}_{candidate_id}_candidate{file_extension}"
        content_type = self._get_content_type(filename)

        try:
            logger.info(f"=== 开始上传到Storage ===")
            logger.info(f"  bucket: {STORAGE_BUCKET}")
            logger.info(f"  filename: {safe_filename}")
            logger.info(f"  size: {len(file_content)} bytes")
            logger.info(f"  content-type: {content_type}")

            try:
                buckets = self.supabase.storage.list_buckets()
                bucket_names = [b.name for b in buckets]
                logger.info(f"  当前buckets: {bucket_names}")
                if STORAGE_BUCKET not in bucket_names:
                    logger.warning(f"  Bucket '{STORAGE_BUCKET}' 不存在，尝试创建...")
                    self.supabase.storage.create_bucket(STORAGE_BUCKET, options={"public": True})
                    logger.info(f"  Bucket '{STORAGE_BUCKET}' 创建成功")
            except Exception as bucket_err:
                logger.warning(f"  检查bucket失败: {bucket_err}")

            logger.info(f"  执行 upload()...")
            response = self.supabase.storage.from_(STORAGE_BUCKET).upload(
                safe_filename,
                file_content,
                file_options={"content-type": content_type}
            )

            logger.info(f"  upload() 响应类型: {type(response)}")
            logger.info(f"  upload() 响应内容: {response}")

            logger.info(f"  执行 get_public_url()...")
            public_url = self.supabase.storage.from_(STORAGE_BUCKET).get_public_url(safe_filename)
            logger.info(f"  public_url: {public_url}")

            logger.info(f"  验证文件是否存在...")
            try:
                files = self.supabase.storage.from_(STORAGE_BUCKET).list()
                logger.info(f"  bucket文件列表: {[f.get('name') for f in files]}")
                uploaded_file = [f for f in files if f.get('name') == safe_filename]
                if uploaded_file:
                    logger.info(f"  验证成功: 文件 {safe_filename} 已存在于bucket中")
                    logger.info(f"  文件详情: {uploaded_file[0]}")
                else:
                    logger.warning(f"  验证失败: 文件 {safe_filename} 未在bucket中找到!")
            except Exception as verify_err:
                logger.warning(f"  验证异常: {verify_err}")

            logger.info(f"=== Storage上传完成 ===")
            logger.info(f"简历已上传到Storage: {safe_filename}, URL: {public_url}")

            return {
                "success": True,
                "path": f"supabase://{safe_filename}",
                "url": public_url
            }
        except Exception as e:
            logger.error(f"=== Storage上传失败 ===")
            logger.error(f"  异常类型: {type(e).__name__}")
            logger.error(f"  异常信息: {str(e)}")
            import traceback
            logger.error(f"  堆栈跟踪:\n{traceback.format_exc()}")
            return {
                "success": False,
                "error": f"{type(e).__name__}: {str(e)}"
            }

    async def download(self, storage_path: str) -> bytes:
        if not self.supabase:
            raise ValueError("Supabase client not initialized")

        actual_path = self._strip_prefix(storage_path)

        try:
            response = self.supabase.storage.from_(STORAGE_BUCKET).download(actual_path)
            logger.info(f"从Storage下载成功: {actual_path}, 大小: {len(response)} bytes")
            return response
        except Exception as e:
            logger.error(f"从Storage下载失败: {str(e)}")
            raise

    async def delete(self, storage_path: str) -> bool:
        if not self.supabase:
            raise ValueError("Supabase client not initialized")

        actual_path = self._strip_prefix(storage_path)

        try:
            self.supabase.storage.from_(STORAGE_BUCKET).remove([actual_path])
            logger.info(f"从Storage删除成功: {actual_path}")
            return True
        except Exception as e:
            logger.error(f"从Storage删除失败: {str(e)}")
            return False

    def get_public_url(self, storage_path: str) -> Optional[str]:
        if not self.supabase:
            return None

        actual_path = self._strip_prefix(storage_path)

        try:
            return self.supabase.storage.from_(STORAGE_BUCKET).get_public_url(actual_path)
        except Exception as e:
            logger.error(f"获取公开URL失败: {str(e)}")
            return None

    def get_path_prefix(self) -> str:
        return "supabase://"

    def matches_path(self, path: str) -> bool:
        if not path:
            return False
        if path.startswith("supabase://"):
            return True
        if path.startswith("http://") or path.startswith("https://"):
            return True
        if len(path) >= 2 and path[1] == ":":
            return False
        if path.startswith("/"):
            return False
        if path.startswith("local://") or path.startswith("company://"):
            return False
        return True

    def _strip_prefix(self, path: str) -> str:
        if path.startswith("supabase://"):
            return path[len("supabase://"):]
        return path
