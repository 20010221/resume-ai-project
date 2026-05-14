import redis
import os
import json
from typing import Optional, Any
import logging

logger = logging.getLogger(__name__)

class RedisClient:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self._initialized = True
        self.enabled = os.getenv("REDIS_ENABLED", "false").lower() == "true"
        self.redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        
        if self.enabled:
            try:
                self.client = redis.from_url(self.redis_url, decode_responses=True)
                self.client.ping()
                logger.info(f"Redis连接成功: {self.redis_url}")
            except Exception as e:
                logger.warning(f"Redis连接失败，缓存功能将被禁用: {str(e)}")
                self.enabled = False
                self.client = None
        else:
            self.client = None
            logger.info("Redis缓存未启用")
    
    def get(self, key: str) -> Optional[Any]:
        if not self.enabled or not self.client:
            return None
        
        try:
            value = self.client.get(key)
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            logger.warning(f"Redis读取失败: {str(e)}")
            return None
    
    def set(self, key: str, value: Any, expire: int = 300):
        if not self.enabled or not self.client:
            return False
        
        try:
            self.client.setex(key, expire, json.dumps(value, default=str))
            return True
        except Exception as e:
            logger.warning(f"Redis写入失败: {str(e)}")
            return False
    
    def delete(self, key: str):
        if not self.enabled or not self.client:
            return False
        
        try:
            self.client.delete(key)
            return True
        except Exception as e:
            logger.warning(f"Redis删除失败: {str(e)}")
            return False
    
    def delete_pattern(self, pattern: str):
        if not self.enabled or not self.client:
            return False
        
        try:
            keys = self.client.keys(pattern)
            if keys:
                self.client.delete(*keys)
            return True
        except Exception as e:
            logger.warning(f"Redis批量删除失败: {str(e)}")
            return False
    
    def exists(self, key: str) -> bool:
        if not self.enabled or not self.client:
            return False
        
        try:
            return self.client.exists(key) > 0
        except Exception as e:
            logger.warning(f"Redis检查失败: {str(e)}")
            return False
    
    def clear_all(self):
        if not self.enabled or not self.client:
            return False
        
        try:
            self.client.flushdb()
            return True
        except Exception as e:
            logger.warning(f"Redis清空失败: {str(e)}")
            return False

redis_client = RedisClient()
