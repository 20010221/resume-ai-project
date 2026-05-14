import os
import uuid
import logging
from pathlib import Path
from typing import Optional, Dict, Any

from app.services.storage_adapters.base import StorageAdapter

logger = logging.getLogger(__name__)


class LocalStorageAdapter(StorageAdapter):

    def __init__(self, base_dir: str = None):
        if base_dir is None:
            base_dir = os.path.join(
                os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))),
                "database", "resumes"
            )
        self.base_dir = base_dir
        os.makedirs(self.base_dir, exist_ok=True)

    async def upload(self, file_content: bytes, filename: str, candidate_id: int) -> Dict[str, Any]:
        try:
            file_extension = Path(filename).suffix.lower()
            safe_filename = f"{uuid.uuid4().hex[:8]}_{candidate_id}_candidate{file_extension}"
            file_path = os.path.join(self.base_dir, safe_filename)

            with open(file_path, "wb") as f:
                f.write(file_content)

            logger.info(f"简历文件已保存到本地: {file_path}, 大小: {len(file_content)} bytes")

            return {
                "success": True,
                "path": f"local://{safe_filename}",
                "url": None
            }
        except Exception as e:
            logger.error(f"本地存储上传失败: {str(e)}")
            return {
                "success": False,
                "error": f"{type(e).__name__}: {str(e)}"
            }

    async def download(self, storage_path: str) -> bytes:
        actual_path = self._resolve_path(storage_path)

        if not os.path.exists(actual_path):
            raise FileNotFoundError(f"本地文件不存在: {actual_path}")

        with open(actual_path, "rb") as f:
            content = f.read()

        logger.info(f"从本地下载成功: {actual_path}, 大小: {len(content)} bytes")
        return content

    async def delete(self, storage_path: str) -> bool:
        actual_path = self._resolve_path(storage_path)

        try:
            if os.path.exists(actual_path):
                os.remove(actual_path)
                logger.info(f"从本地删除成功: {actual_path}")
                return True
            else:
                logger.warning(f"本地文件不存在，跳过删除: {actual_path}")
                return True
        except Exception as e:
            logger.error(f"从本地删除失败: {str(e)}")
            return False

    def get_public_url(self, storage_path: str) -> Optional[str]:
        return None

    def get_path_prefix(self) -> str:
        return "local://"

    def matches_path(self, path: str) -> bool:
        if not path:
            return False
        if path.startswith("local://"):
            return True
        if len(path) >= 2 and path[1] == ":":
            return True
        if path.startswith("/"):
            return True
        return False

    def _resolve_path(self, path: str) -> str:
        if path.startswith("local://"):
            filename = path[len("local://"):]
            return os.path.join(self.base_dir, filename)
        if len(path) >= 2 and path[1] == ":":
            return path
        if path.startswith("/"):
            return path
        return os.path.join(self.base_dir, path)

    async def save_from_upload(self, candidate_id: int, file, resume_dir: str = None) -> str:
        target_dir = resume_dir or self.base_dir
        os.makedirs(target_dir, exist_ok=True)

        original_filename = Path(file.filename).name
        file_extension = Path(original_filename).suffix.lower()
        safe_filename = f"{uuid.uuid4().hex[:8]}_{candidate_id}_candidate{file_extension}"
        file_path = os.path.join(target_dir, safe_filename)
        content = await file.read()
        with open(file_path, "wb") as f:
            f.write(content)
        logger.info(f"简历文件已保存: {file_path}, 大小: {len(content)} bytes")
        return file_path
