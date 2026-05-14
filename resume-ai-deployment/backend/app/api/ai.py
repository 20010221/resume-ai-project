from fastapi import APIRouter, HTTPException, Depends
from app.services.ai_service import AIService
from app.middleware.auth_middleware import require_access

router = APIRouter()


@router.get("/health")
async def ai_health_check():
    """检查AI服务状态和大模型API连接"""
    ai_service = AIService()
    return {
        "nvidia_api_configured": bool(ai_service.api_key),
        "nvidia_api_url": ai_service.nvidia_api_url,
        "model": ai_service.model,
        "status": "configured" if ai_service.api_key else "not_configured"
    }


@router.post("/test-nvidia-api")
async def test_nvidia_api():
    """测试NVIDIA API连接（不使用候选人数据）"""
    ai_service = AIService()
    test_result = await ai_service._call_nvidia_api(
        system_prompt="你是一个助手，只返回JSON格式: {\"status\": \"ok\", \"message\": \"连接成功\"}",
        user_prompt="请确认连接正常",
        temperature=0.1,
        max_tokens=100
    )
    return {
        "api_call_success": bool(test_result),
        "response_preview": test_result[:200] if test_result else None
    }


@router.post("/test-extract")
async def test_extract():
    """测试简历信息提取（使用示例简历文本）"""
    ai_service = AIService()
    sample_resume = """
    姓名：张三
    邮箱：zhangsan@example.com
    电话：13800138000
    学历：本科
    专业：计算机科学与技术
    工作年限：5年
    技能：Python, Java, Machine Learning
    """
    result = await ai_service.extract_resume_profile(sample_resume)
    return result


@router.post("/test-score")
async def test_score():
    """测试AI评分功能（使用示例简历和岗位）"""
    ai_service = AIService()
    sample_resume = """
    张三，5年经验，精通Python和Java开发，
    熟悉机器学习和深度学习，
    本科计算机科学与技术专业。
    """
    result = await ai_service._generate_score(sample_resume, job_id=None)
    return result


@router.post("/analyze-resume/{candidate_id}")
async def analyze_resume(candidate_id: int, current_user=Depends(require_access(["director", "hr"]))):
    try:
        ai_service = AIService()
        result = await ai_service.analyze_resume(candidate_id)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))