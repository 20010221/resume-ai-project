from fastapi import APIRouter, HTTPException, Depends
from app.database import check_db_connection, AsyncSessionLocal
from app.middleware.auth_middleware import require_access
from sqlalchemy import text
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/debug", tags=["debug"])


@router.get("/database-connection")
async def check_database_connection(current_user=Depends(require_access(["boss", "admin"]))):
    result = {
        "database_initialized": True,
        "test_query": None
    }

    try:
        is_connected = await check_db_connection()
        if is_connected:
            async with AsyncSessionLocal() as session:
                r = await session.execute(text("SELECT count(*) FROM hr"))
                count = r.scalar()
                result["test_query"] = {
                    "success": True,
                    "hr_count": count
                }
        else:
            result["test_query"] = {"success": False, "error": "Connection failed"}
    except Exception as e:
        result["test_query"] = {"success": False, "error": str(e)}

    return result


@router.get("/hr-interviewers-table")
async def check_hr_interviewers_table(current_user=Depends(require_access(["boss", "admin"]))):
    result = {
        "table_exists": False,
        "row_count": 0,
        "error": None
    }

    try:
        async with AsyncSessionLocal() as session:
            r = await session.execute(text("SELECT count(*) FROM hr_interviewers"))
            result["table_exists"] = True
            result["row_count"] = r.scalar()
    except Exception as e:
        result["error"] = str(e)
        logger.error(f"检查hr_interviewers表失败: {e}")

    return result


@router.get("/test-insert")
async def test_insert_interviewer(current_user=Depends(require_access(["boss", "admin"]))):
    result = {
        "success": False,
        "message": None,
        "error": None
    }

    try:
        from app.models.db_repository import HrInterviewerRepo
        test_name = f"测试诊断_{current_user.get('email', 'unknown')}"

        existing = await HrInterviewerRepo.find_by_name(test_name)
        if existing:
            result["message"] = "Test interviewer already exists"
            result["success"] = True
            return result

        created = await HrInterviewerRepo.create({
            "name": test_name,
            "department": "诊断测试",
            "is_active": True
        })

        if created:
            result["success"] = True
            result["message"] = "Insert successful"
            result["inserted_id"] = created.id
            await HrInterviewerRepo.delete_by_name(test_name)
        else:
            result["error"] = "Insert returned no data"

    except Exception as e:
        result["error"] = str(e)
        logger.error(f"测试插入失败: {e}")

    return result
