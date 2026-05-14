from functools import wraps
from app.cache.redis_client import redis_client
import hashlib
import json
import logging

logger = logging.getLogger(__name__)

def cache_result(expire=300, key_prefix="cache"):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            cache_key = _generate_cache_key(key_prefix, func.__name__, args, kwargs)
            
            cached = redis_client.get(cache_key)
            if cached is not None:
                logger.debug(f"缓存命中: {cache_key}")
                return cached
            
            result = func(*args, **kwargs)
            
            if result is not None:
                try:
                    redis_client.set(cache_key, result, expire)
                    logger.debug(f"缓存已设置: {cache_key}")
                except Exception as e:
                    logger.warning(f"缓存设置失败: {str(e)}")
            
            return result
        return wrapper
    return decorator

def cache_list_result(expire=300, key_prefix="cache"):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            cache_key = _generate_cache_key(key_prefix, func.__name__, args, kwargs)
            
            cached = redis_client.get(cache_key)
            if cached is not None:
                logger.debug(f"缓存命中: {cache_key}")
                return cached
            
            result = func(*args, **kwargs)
            
            if result is not None and len(result) > 0:
                try:
                    serializable_result = _make_serializable(result)
                    redis_client.set(cache_key, serializable_result, expire)
                    logger.debug(f"缓存已设置: {cache_key}")
                except Exception as e:
                    logger.warning(f"缓存设置失败: {str(e)}")
            
            return result
        return wrapper
    return decorator

def invalidate_cache(key_pattern):
    try:
        redis_client.delete_pattern(key_pattern)
        logger.debug(f"缓存已失效: {key_pattern}")
    except Exception as e:
        logger.warning(f"缓存失效失败: {str(e)}")

def _generate_cache_key(prefix, func_name, args, kwargs):
    key_data = {
        "args": [str(arg) for arg in args],
        "kwargs": {k: str(v) for k, v in kwargs.items()}
    }
    key_hash = hashlib.md5(json.dumps(key_data, sort_keys=True).encode()).hexdigest()
    return f"{prefix}:{func_name}:{key_hash}"

def _make_serializable(obj):
    if isinstance(obj, list):
        return [_make_serializable(item) for item in obj]
    elif hasattr(obj, '__dict__'):
        return obj.__dict__
    elif hasattr(obj, 'keys'):
        return dict(obj)
    else:
        return obj
