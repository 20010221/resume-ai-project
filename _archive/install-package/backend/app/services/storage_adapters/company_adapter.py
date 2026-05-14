import os
import uuid
import logging
from typing import Optional, Dict, Any

import httpx

from app.services.storage_adapters.base import StorageAdapter

logger = logging.getLogger(__name__)


class CompanyResumeAdapter(StorageAdapter):
    """
    公司简历库存储适配器

    通过公司简历库的 REST API 实现文件的上传、下载和删除。
    需要配置以下环境变量：
    - COMPANY_RESUME_API_URL: 公司简历库 API 地址
    - COMPANY_RESUME_API_KEY: 公司简历库 API 密钥
    - COMPANY_RESUME_BUCKET: 公司简历库存储桶名称（可选，默认 "resumes"）

    路径格式: company://{file_id}
    """

    def __init__(self, api_url: str = None, api_key: str = None, bucket: str = "resumes"):
        self.api_url = (api_url or os.getenv("COMPANY_RESUME_API_URL", "")).rstrip("/")
        self.api_key = api_key or os.getenv("COMPANY_RESUME_API_KEY", "")
        self.bucket = bucket or os.getenv("COMPANY_RESUME_BUCKET", "resumes")
        self.timeout = 30.0

        if not self.api_url:
            logger.warning("公司简历库 API URL 未配置，适配器将无法正常工作")

    def _get_headers(self) -> Dict[str, str]:
        headers = {
            "Content-Type": "application/json",
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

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
        if not self.api_url:
            logger.error("公司简历库 API URL 未配置")
            return {"success": False, "error": "Company resume API URL not configured"}

        file_extension = os.path.splitext(filename)[1].lower()
        safe_filename = f"{uuid.uuid4().hex[:8]}_{candidate_id}_candidate{file_extension}"
        content_type = self._get_content_type(filename)

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                upload_url = f"{self.api_url}/api/v1/files/upload"

                files = {
                    "file": (safe_filename, file_content, content_type),
                }
                data = {
                    "bucket": self.bucket,
                    "metadata": f'{{"candidate_id": {candidate_id}, "original_filename": "{filename}"}}',
                }
                headers = {}
                if self.api_key:
                    headers["Authorization"] = f"Bearer {self.api_key}"

                response = await client.post(
                    upload_url,
                    files=files,
                    data=data,
                    headers=headers,
                )

                if response.status_code in (200, 201):
                    result = response.json()
                    file_id = result.get("file_id") or result.get("id") or safe_filename
                    file_url = result.get("url") or result.get("download_url")

                    logger.info(f"上传到公司简历库成功: {file_id}, URL: {file_url}")

                    return {
                        "success": True,
                        "path": f"company://{file_id}",
                        "url": file_url
                    }
                else:
                    error_msg = f"上传失败: HTTP {response.status_code}, {response.text}"
                    logger.error(error_msg)
                    return {"success": False, "error": error_msg}

        except httpx.ConnectError as e:
            error_msg = f"无法连接公司简历库: {str(e)}"
            logger.error(error_msg)
            return {"success": False, "error": error_msg}
        except httpx.TimeoutException as e:
            error_msg = f"公司简历库请求超时: {str(e)}"
            logger.error(error_msg)
            return {"success": False, "error": error_msg}
        except Exception as e:
            error_msg = f"{type(e).__name__}: {str(e)}"
            logger.error(f"上传到公司简历库异常: {error_msg}")
            return {"success": False, "error": error_msg}

    async def download(self, storage_path: str) -> bytes:
        if not self.api_url:
            raise ValueError("Company resume API URL not configured")

        file_id = self._strip_prefix(storage_path)

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                download_url = f"{self.api_url}/api/v1/files/download/{file_id}"
                headers = {}
                if self.api_key:
                    headers["Authorization"] = f"Bearer {self.api_key}"

                response = await client.get(download_url, headers=headers)

                if response.status_code == 200:
                    content = response.content
                    logger.info(f"从公司简历库下载成功: {file_id}, 大小: {len(content)} bytes")
                    return content
                else:
                    raise Exception(f"下载失败: HTTP {response.status_code}, {response.text}")

        except httpx.ConnectError as e:
            raise Exception(f"无法连接公司简历库: {str(e)}")
        except httpx.TimeoutException as e:
            raise Exception(f"公司简历库请求超时: {str(e)}")

    async def delete(self, storage_path: str) -> bool:
        if not self.api_url:
            raise ValueError("Company resume API URL not configured")

        file_id = self._strip_prefix(storage_path)

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                delete_url = f"{self.api_url}/api/v1/files/{file_id}"
                headers = {}
                if self.api_key:
                    headers["Authorization"] = f"Bearer {self.api_key}"

                response = await client.delete(delete_url, headers=headers)

                if response.status_code in (200, 204):
                    logger.info(f"从公司简历库删除成功: {file_id}")
                    return True
                else:
                    logger.error(f"从公司简历库删除失败: HTTP {response.status_code}, {response.text}")
                    return False

        except httpx.ConnectError as e:
            logger.error(f"无法连接公司简历库: {str(e)}")
            return False
        except httpx.TimeoutException as e:
            logger.error(f"公司简历库请求超时: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"从公司简历库删除异常: {str(e)}")
            return False

    def get_public_url(self, storage_path: str) -> Optional[str]:
        if not self.api_url:
            return None

        file_id = self._strip_prefix(storage_path)
        return f"{self.api_url}/api/v1/files/download/{file_id}"

    def get_path_prefix(self) -> str:
        return "company://"

    def matches_path(self, path: str) -> bool:
        if not path:
            return False
        return path.startswith("company://")

    def _strip_prefix(self, path: str) -> str:
        if path.startswith("company://"):
            return path[len("company://"):]
        return path
