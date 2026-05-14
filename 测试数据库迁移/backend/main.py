from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from app.api import candidates, interviews, ai, settings, auth, jobs, job_interviewers, feishu_callback, hrs, feishu_test, attachments, announcements, interviewers, debug, talent_pool
from app.database import init_db
from app.websocket_manager import manager
from app.services.scheduler_service import start_scheduler
import asyncio
import json
import logging

logger = logging.getLogger(__name__)

app = FastAPI(title="AI辅助招聘管理系统API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, client_id: str = "anonymous"):
    from app.websocket_manager import manager

    await manager.connect(websocket, client_id)

    await manager.subscribe(client_id, [
        "candidate_created",
        "candidate_updated",
        "candidate_deleted",
        "job_created",
        "job_updated",
        "job_deleted",
        "interview_created",
        "interview_updated",
        "interview_deleted",
        "interview_approval_updated",
        "scheduler_status",
        "announcement_created",
        "announcement_updated",
        "announcement_deleted"
    ])

    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
            elif data.startswith("subscribe:"):
                event_types = data.replace("subscribe:", "").split(",")
                await manager.subscribe(client_id, event_types)
                await websocket.send_text(json.dumps({"type": "subscribed", "events": event_types}))
            elif data.startswith("unsubscribe:"):
                event_types = data.replace("unsubscribe:", "").split(",")
                await manager.unsubscribe(client_id, event_types)
                await websocket.send_text(json.dumps({"type": "unsubscribed", "events": event_types}))
    except WebSocketDisconnect:
        manager.disconnect(websocket, client_id)
    except Exception as e:
        logger.error(f"WebSocket错误: {str(e)}")
        manager.disconnect(websocket, client_id)

@app.websocket("/ws/jobs")
async def websocket_jobs_endpoint(websocket: WebSocket):
    await manager.connect(websocket, "jobs")
    try:
        while True:
            data = await websocket.receive_text()
            await manager.send_personal_message(f"收到: {data}", websocket)
    except WebSocketDisconnect:
        manager.disconnect(websocket, "jobs")
    except Exception as e:
        print(f"WebSocket错误: {str(e)}")
        manager.disconnect(websocket, "jobs")

app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(candidates.router, prefix="/api/candidates", tags=["candidates"])
app.include_router(interviews.router, prefix="/api/interviews", tags=["interviews"])
app.include_router(ai.router, prefix="/api/ai", tags=["ai"])
app.include_router(settings.router, prefix="/api/settings", tags=["settings"])
app.include_router(jobs.router, prefix="/api/jobs", tags=["jobs"])
app.include_router(job_interviewers.router, prefix="/api", tags=["job-interviewers"])
app.include_router(interviewers.router, prefix="/api", tags=["interviewers"])
app.include_router(feishu_callback.router, prefix="/api/feishu", tags=["feishu-callback"])
app.include_router(hrs.router, prefix="/api", tags=["hrs"])
app.include_router(feishu_test.router, prefix="/api", tags=["feishu-test"])
app.include_router(attachments.router, prefix="/api/candidates", tags=["attachments"])
app.include_router(announcements.router, prefix="/api/announcements", tags=["announcements"])
app.include_router(debug.router, prefix="/api", tags=["debug"])
app.include_router(talent_pool.router, prefix="/api/talent-pool", tags=["talent-pool"])

@app.on_event("startup")
async def startup_event():
    await init_db()
    start_scheduler()
    
    # ========== 飞书长连接服务启动 ==========
    from app.services.feishu_websocket_service import feishu_ws_service
    feishu_ws_service.start()
    logger.info("✅ 飞书长连接服务已启动 - 可接收卡片交互回调")
    # ========== 飞书长连接服务结束 ==========

@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭时清理资源"""
    # 停止飞书长连接服务
    from app.services.feishu_websocket_service import feishu_ws_service
    feishu_ws_service.stop()
    logger.info("飞书长连接服务已停止")

@app.get("/")
async def root():
    return {"message": "AI辅助招聘管理系统API"}

@app.get("/health")
async def health_check():
    from app.database import check_db_connection
    from app.services.api_rate_limiter import api_rate_limiter
    from app.services.ai_queue_manager import ai_queue_manager
    import os

    health_status = {
        "status": "healthy",
        "services": {}
    }

    try:
        is_connected = await check_db_connection()
        if is_connected:
            health_status["services"]["database"] = "healthy"
        else:
            health_status["status"] = "degraded"
            health_status["services"]["database"] = "unhealthy: connection failed"
    except Exception as e:
        health_status["status"] = "degraded"
        health_status["services"]["database"] = f"unhealthy: {str(e)}"

    try:
        nvidia_key = os.getenv("NVIDIA_API_KEY")
        if nvidia_key:
            health_status["services"]["nvidia_api"] = "configured"
        else:
            health_status["services"]["nvidia_api"] = "not_configured"
    except Exception as e:
        health_status["services"]["nvidia_api"] = f"error: {str(e)}"

    try:
        queue_status = ai_queue_manager.get_status()
        health_status["services"]["ai_queue"] = {
            "status": "healthy",
            "current_running": queue_status.get("current_running", 0),
            "waiting_count": queue_status.get("waiting_count", 0)
        }
    except Exception as e:
        health_status["services"]["ai_queue"] = f"error: {str(e)}"

    try:
        rate_limiter_status = api_rate_limiter.get_status()
        health_status["services"]["rate_limiter"] = {
            "status": "healthy",
            "available_tokens": rate_limiter_status.get("available_tokens", 0),
            "max_tokens": rate_limiter_status.get("max_tokens", 0)
        }
    except Exception as e:
        health_status["services"]["rate_limiter"] = f"error: {str(e)}"

    try:
        from app.services.feishu_websocket_service import feishu_ws_service
        health_status["services"]["feishu_websocket"] = {
            "status": "connected" if feishu_ws_service.running else "disconnected",
            "app_id": feishu_ws_service.app_id[:10] + "..." if feishu_ws_service.app_id else "not_configured"
        }
    except Exception as e:
        health_status["services"]["feishu_websocket"] = f"error: {str(e)}"

    return health_status
