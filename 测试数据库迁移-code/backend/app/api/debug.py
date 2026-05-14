from fastapi import APIRouter, HTTPException, Depends
from app.database import supabase
from app.middleware.auth_middleware import require_access
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/debug", tags=["debug"])


@router.get("/supabase-connection")
async def check_supabase_connection(current_user=Depends(require_access(["boss", "admin"]))):
    """检查Supabase连接状态"""
    result = {
        "supabase_initialized": supabase is not None,
        "supabase_url": supabase.supabase_url if supabase else None,
        "test_query": None
    }
    
    if supabase:
        try:
            response = supabase.table("hr").select("id").limit(1).execute()
            result["test_query"] = {
                "success": True,
                "data_count": len(response.data) if response.data else 0
            }
        except Exception as e:
            result["test_query"] = {
                "success": False,
                "error": str(e)
            }
    
    return result


@router.get("/hr-interviewers-table")
async def check_hr_interviewers_table(current_user=Depends(require_access(["boss", "admin"]))):
    """检查hr_interviewers表是否存在及状态"""
    result = {
        "table_exists": False,
        "columns": [],
        "row_count": 0,
        "error": None
    }
    
    try:
        # 尝试查询表结构
        response = supabase.table("hr_interviewers").select("*").limit(0).execute()
        result["table_exists"] = True
        result["columns"] = list(response.data[0].keys()) if response.data else []
        
        # 查询行数
        count_response = supabase.table("hr_interviewers").select("*", count="exact").execute()
        result["row_count"] = count_response.count if hasattr(count_response, 'count') else 0
    except Exception as e:
        result["error"] = str(e)
        logger.error(f"检查hr_interviewers表失败: {e}")
    
    return result


@router.get("/rls-policies")
async def check_rls_policies(current_user=Depends(require_access(["boss", "admin"]))):
    """检查RLS策略配置"""
    result = {
        "policies": [],
        "error": None
    }
    
    try:
        # 查询hr_interviewers表的RLS策略
        response = supabase.rpc("get_rls_policies", {"table_name": "hr_interviewers"})
        result["policies"] = response.data if response.data else []
    except Exception as e:
        result["error"] = str(e)
        logger.error(f"查询RLS策略失败: {e}")
        
        # 如果RPC不可用，尝试直接查询
        try:
            response = supabase.table("pg_policies").select("*").eq("tablename", "hr_interviewers").execute()
            result["policies"] = response.data if response.data else []
        except Exception as e2:
            result["error"] = f"{str(e)}; Also failed pg_policies: {str(e2)}"
    
    return result


@router.get("/test-insert")
async def test_insert_interviewer(current_user=Depends(require_access(["boss", "admin"]))):
    """测试插入面试官数据"""
    result = {
        "success": False,
        "message": None,
        "error": None
    }
    
    try:
        test_name = f"测试诊断_{current_user.get('email', 'unknown')}"
        
        # 检查是否已存在
        existing = supabase.table("hr_interviewers").select("*").eq("name", test_name).execute()
        if existing.data:
            result["message"] = "Test interviewer already exists"
            result["success"] = True
            return result
        
        # 尝试插入
        response = supabase.table("hr_interviewers").insert({
            "name": test_name,
            "department": "诊断测试",
            "is_active": True
        }).execute()
        
        if response.data:
            result["success"] = True
            result["message"] = "Insert successful"
            result["inserted_id"] = response.data[0].get("id")
            
            # 清理测试数据
            supabase.table("hr_interviewers").delete().eq("name", test_name).execute()
        else:
            result["error"] = "Insert returned no data"
            
    except Exception as e:
        result["error"] = str(e)
        logger.error(f"测试插入失败: {e}")
    
    return result
