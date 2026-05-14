import os
import uuid
import logging
from typing import Optional, Dict, Any
from minio import Minio
from minio.error import S3Error
from app.services.storage_adapters.base import StorageAdapter

logger = logging.getLogger(__name__)

STORAGE_BUCKET = "resumes"


class MinIOStorageAdapter(StorageAdapter):

    def __init__(self, endpoint: str = None, access_key: str = None, secret_key: str = None, secure: bool = False, bucket: str = None):
        self.endpoint = endpoint or os.getenv("MINIO_ENDPOINT", "localhost:9000")
        self.access_key = access_key or os.getenv("MINIO_ROOT_USER", "minioadmin")
        self.secret_key = secret_key or os.getenv("MINIO_ROOT_PASSWORD", "minioadmin123")
        self.secure = secure or os.getenv("MINIO_USE_SSL", "false").lower() == "true"
        self.bucket = bucket or os.getenv("MINIO_BUCKET", STORAGE_BUCKET)
        self._client = None

    def _get_client(self) -> Minio:
        if self._client is None:
            self._client = Minio(
                self.endpoint,
                access_key=self.access_key,
                secret_key=self.secret_key,
                secure=self.secure
            )
            self._ensure_bucket()
        return self._client

    def _ensure_bucket(self):
        try:
            if not self._client.bucket_exists(self.bucket):
                self._client.make_bucket(self.bucket)
                logger.info(f"Created MinIO bucket: {self.bucket}")
        except S3Error as e:
            logger.warning(f"Failed to ensure bucket: {e}")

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
        try:
            client = self._get_client()
            file_extension = os.path.splitext(filename)[1].lower()
            safe_filename = f"{uuid.uuid4().hex[:8]}_{candidate_id}_candidate{file_extension}"
            content_type = self._get_content_type(filename)
            content_length = len(file_content)

            from io import BytesIO
            client.put_object(
                self.bucket,
                safe_filename,
                BytesIO(file_content),
                content_length,
                content_type=content_type
            )

            public_url = self.get_public_url(f"minio://{safe_filename}")
            logger.info(f"Uploaded to MinIO: {safe_filename}, size: {content_length} bytes")

            return {
                "success": True,
                "path": f"minio://{safe_filename}",
                "url": public_url
            }
        except S3Error as e:
            logger.error(f"MinIO upload failed: {e}")
            return {"success": False, "error": f"MinIO upload failed: {str(e)}"}
        except Exception as e:
            logger.error(f"MinIO upload error: {e}")
            return {"success": False, "error": f"{type(e).__name__}: {str(e)}"}

    async def download(self, storage_path: str) -> bytes:
        client = self._get_client()
        actual_path = self._strip_prefix(storage_path)

        try:
            response = client.get_object(self.bucket, actual_path)
            content = response.read()
            response.close()
            response.release_conn()
            logger.info(f"Downloaded from MinIO: {actual_path}, size: {len(content)} bytes")
            return content
        except S3Error as e:
            logger.error(f"MinIO download failed: {e}")
            raise
        except Exception as e:
            logger.error(f"MinIO download error: {e}")
            raise

    async def delete(self, storage_path: str) -> bool:
        client = self._get_client()
        actual_path = self._strip_prefix(storage_path)

        try:
            client.remove_object(self.bucket, actual_path)
            logger.info(f"Deleted from MinIO: {actual_path}")
            return True
        except S3Error as e:
            logger.error(f"MinIO delete failed: {e}")
            return False
        except Exception as e:
            logger.error(f"MinIO delete error: {e}")
            return False

    def get_public_url(self, storage_path: str) -> Optional[str]:
        actual_path = self._strip_prefix(storage_path)
        protocol = "https" if self.secure else "http"
        return f"{protocol}://{self.endpoint}/{self.bucket}/{actual_path}"

    def get_path_prefix(self) -> str:
        return "minio://"

    def matches_path(self, path: str) -> bool:
        if not path:
            return False
        return path.startswith("minio://")

    def _strip_prefix(self, path: str) -> str:
        if path.startswith("minio://"):
            return path[len("minio://"):]
        return path
