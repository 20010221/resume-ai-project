import asyncio
import logging
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)


class TokenBucketRateLimiter:
    def __init__(self, max_tokens: int = 40, refill_rate: float = 40.0):
        self.max_tokens = max_tokens
        self.tokens = float(max_tokens)
        self.refill_rate = refill_rate
        self.last_refill = datetime.now()
        self._lock = asyncio.Lock()
        self._waiting_tasks = 0
        self._acquired_tokens = {}

    def _refill(self):
        now = datetime.now()
        elapsed_seconds = (now - self.last_refill).total_seconds()

        if elapsed_seconds >= 1.0:
            tokens_to_add = (elapsed_seconds / 60.0) * self.refill_rate
            self.tokens = min(self.max_tokens, self.tokens + tokens_to_add)
            self.last_refill = now

        return self.tokens

    async def acquire(self, tokens: int = 1, timeout: Optional[float] = None):
        token_id = id(asyncio.current_task())
        acquired_amount = 0

        async with self._lock:
            self._waiting_tasks += 1
            logger.info(f"API令牌请求: 需要 {tokens} 个令牌, 当前可用: {int(self.tokens)}, 等待任务数: {self._waiting_tasks}")

        start_time = datetime.now()

        while True:
            async with self._lock:
                self._refill()

                if self.tokens >= tokens:
                    self.tokens -= tokens
                    acquired_amount = tokens
                    self._waiting_tasks -= 1
                    self._acquired_tokens[token_id] = acquired_amount
                    logger.info(f"API令牌获取成功: 预占 {tokens} 个令牌, 剩余: {int(self.tokens)}, 等待任务数: {self._waiting_tasks}")
                    return token_id

                if timeout:
                    elapsed = (datetime.now() - start_time).total_seconds()
                    if elapsed >= timeout:
                        self._waiting_tasks -= 1
                        logger.warning(f"API令牌获取超时: 需要等待 {tokens} 个令牌, 超时 {timeout} 秒")
                        return None

                wait_time = (tokens - self.tokens) / self.refill_rate * 60.0
                logger.info(f"API令牌不足: 需等待 {wait_time:.1f} 秒补充令牌, 当前: {int(self.tokens)}/{self.max_tokens}")

            await asyncio.sleep(min(wait_time, 5.0))

    def release(self, token_id, tokens: int = 1):
        if token_id and token_id in self._acquired_tokens:
            self.tokens = min(self.max_tokens, self.tokens + tokens)
            del self._acquired_tokens[token_id]
            logger.info(f"API令牌释放: 归还 {tokens} 个令牌, 当前: {int(self.tokens)}")

    def confirm(self, token_id, tokens: int = 1):
        if token_id and token_id in self._acquired_tokens:
            del self._acquired_tokens[token_id]
            logger.info(f"API令牌确认: 消耗 {tokens} 个令牌 (调用成功)")

    def get_status(self):
        return {
            "max_tokens": self.max_tokens,
            "available_tokens": int(self.tokens),
            "refill_rate_per_minute": self.refill_rate,
            "waiting_tasks": self._waiting_tasks,
            "acquired_tokens_count": len(self._acquired_tokens)
        }

    def reset(self):
        self.tokens = float(self.max_tokens)
        self.last_refill = datetime.now()
        self._acquired_tokens.clear()
        logger.info("API令牌桶已重置")


api_rate_limiter = TokenBucketRateLimiter(max_tokens=40, refill_rate=40.0)
