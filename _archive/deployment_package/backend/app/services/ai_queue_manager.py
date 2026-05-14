import asyncio
import time
from typing import Optional, List
from dataclasses import dataclass, field
from datetime import datetime
from collections import deque
import logging

logger = logging.getLogger(__name__)

@dataclass
class QueuedTask:
    task_id: str
    candidate_id: int
    started_at: Optional[datetime] = None
    queued_at: datetime = field(default_factory=datetime.now)

class AIQueueManager:
    def __init__(self, max_concurrent: int = 3):
        self.semaphore = asyncio.Semaphore(max_concurrent)
        self.max_concurrent = max_concurrent
        self.queue = deque()
        self.current_tasks = {}
        self._lock = asyncio.Lock()
    
    async def acquire(self, task_id: str, candidate_id: int) -> bool:
        queued_task = QueuedTask(
            task_id=task_id,
            candidate_id=candidate_id,
            queued_at=datetime.now()
        )
        self.queue.append(queued_task)
        queue_position = len(self.queue) - 1

        logger.info(f"任务 {task_id} 加入队列，当前队列位置: {queue_position}")

        await self.semaphore.acquire()

        async with self._lock:
            if queued_task in self.queue:
                self.queue.remove(queued_task)
            queued_task.started_at = datetime.now()
            self.current_tasks[task_id] = queued_task

        logger.info(f"任务 {task_id} 开始执行，当前运行任务数: {len(self.current_tasks)}")
        return True
    
    def release(self, task_id: str):
        if task_id in self.current_tasks:
            del self.current_tasks[task_id]
        self.semaphore.release()
        logger.info(f"任务 {task_id} 执行完成，释放信号量")

    def get_status(self) -> dict:
        return {
            "max_concurrent": self.max_concurrent,
            "current_running": len(self.current_tasks),
            "waiting_count": len(self.queue),
            "queue_list": [
                {
                    "task_id": q.task_id,
                    "candidate_id": q.candidate_id,
                    "queued_seconds": (datetime.now() - q.queued_at).total_seconds()
                }
                for q in self.queue
            ]
        }
    
    def get_estimated_wait(self, task_id: str = None) -> int:
        if not self.queue:
            return 0

        if task_id:
            try:
                queue_index = next(
                    i for i, q in enumerate(self.queue) if q.task_id == task_id
                )
                avg_task_duration = 45
                return queue_index * avg_task_duration
            except StopIteration:
                pass

        return len(self.queue) * 45

    def get_queue_position(self, task_id: str) -> int:
        for i, q in enumerate(self.queue):
            if q.task_id == task_id:
                return i + 1
        return -1

ai_queue_manager = AIQueueManager(max_concurrent=2)
