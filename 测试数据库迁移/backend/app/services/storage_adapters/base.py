from abc import ABC, abstractmethod
from typing import Optional, Dict, Any


class StorageAdapter(ABC):
    """存储适配器抽象基类，所有存储后端必须实现此接口"""

    @abstractmethod
    async def upload(self, file_content: bytes, filename: str, candidate_id: int) -> Dict[str, Any]:
        """
        上传文件到存储后端

        Args:
            file_content: 文件字节内容
            filename: 原始文件名
            candidate_id: 候选人ID，用于生成唯一文件名

        Returns:
            dict 包含:
                - success (bool): 是否成功
                - path (str): 存储路径/标识符
                - url (Optional[str]): 公开访问URL（如有）
                - error (Optional[str]): 错误信息（失败时）
        """
        pass

    @abstractmethod
    async def download(self, storage_path: str) -> bytes:
        """
        从存储后端下载文件

        Args:
            storage_path: 存储路径/标识符

        Returns:
            文件字节内容
        """
        pass

    @abstractmethod
    async def delete(self, storage_path: str) -> bool:
        """
        从存储后端删除文件

        Args:
            storage_path: 存储路径/标识符

        Returns:
            是否删除成功
        """
        pass

    @abstractmethod
    def get_public_url(self, storage_path: str) -> Optional[str]:
        """
        获取文件的公开访问URL

        Args:
            storage_path: 存储路径/标识符

        Returns:
            公开URL，如不支持则返回None
        """
        pass

    @abstractmethod
    def get_path_prefix(self) -> str:
        """
        获取此适配器的路径前缀标识符

        用于 is_storage_path 判断路径归属

        Returns:
            路径前缀字符串，如 'supabase://', 'local://', 'company://'
        """
        pass

    @abstractmethod
    def matches_path(self, path: str) -> bool:
        """
        判断给定路径是否属于此适配器

        Args:
            path: 存储路径

        Returns:
            是否属于此适配器
        """
        pass
