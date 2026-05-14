from fastapi import APIRouter, HTTPException, Depends
from app.models.talent_pool import TalentPool
from app.models.candidate import Candidate
from app.models.interview import Interview
from app.schemas.talent_pool import TalentPoolCreate, TalentPoolUpdate, TalentPoolResponse
from app.schemas.candidate import CandidateCreate
from app.middleware.auth_middleware import require_access
from app.websocket_manager import manager
from datetime import datetime
import logging

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/stats")
async def get_talent_pool_stats(current_user=Depends(require_access(["director", "hr"]))):
    try:
        stats = TalentPool.get_stats()
        return stats
    except Exception as e:
        logger.error(f"获取人才库统计失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取人才库统计失败")


@router.get("/", response_model=list[TalentPoolResponse])
async def get_talent_pool_list(
    category: str = None,
    status: str = None,
    job_id: int = None,
    skills: str = None,
    score_min: int = None,
    score_max: int = None,
    name: str = None,
    current_user=Depends(require_access(["director", "hr"]))
):
    try:
        if category or status or job_id or skills or score_min is not None or score_max is not None or name:
            return TalentPool.get_filtered(
                category=category, status=status, job_id=job_id,
                skills=skills, score_min=score_min, score_max=score_max, name=name
            )
        return TalentPool.get_all()
    except Exception as e:
        logger.error(f"获取人才库列表失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取人才库列表失败: {str(e)}")


@router.get("/{talent_id}", response_model=TalentPoolResponse)
async def get_talent_pool_detail(talent_id: int, current_user=Depends(require_access(["director", "hr"]))):
    talent = TalentPool.get_by_id(talent_id)
    if not talent:
        raise HTTPException(status_code=404, detail="人才库记录不存在")
    return talent


@router.post("/", response_model=TalentPoolResponse)
async def create_talent_pool_record(talent: TalentPoolCreate, current_user=Depends(require_access(["hr", "director"]))):
    result = TalentPool.create(talent)
    if not result:
        raise HTTPException(status_code=500, detail="创建人才库记录失败")
    await manager.broadcast("talent_pool_created", "talent_pool")
    return result


@router.post("/from-candidate/{candidate_id}", response_model=TalentPoolResponse)
async def add_candidate_to_talent_pool(
    candidate_id: int,
    category: str = "hiring_reserve",
    notes: str = None,
    current_user=Depends(require_access(["hr", "director"]))
):
    candidate = Candidate.get_by_id(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="候选人不存在")

    allowed_statuses = ["面试通过", "面试未通过"]
    if candidate.status not in allowed_statuses:
        raise HTTPException(status_code=400, detail="只有面试完毕的候选人才能转入人才库")

    from app.database import supabase
    dup_check = supabase.table("talent_pool").select("id").eq("source_candidate_id", candidate_id).eq("status", "active").execute()
    if dup_check.data:
        raise HTTPException(status_code=409, detail="该候选人已在人才库中")

    source_note = ""
    if candidate.status == "面试未通过":
        source_note = "面试未通过转入"
    elif candidate.status == "面试通过":
        source_note = "面试通过后转入"

    final_notes = f"{source_note}；{notes}" if notes else source_note if source_note else notes

    interview_feedback = None
    hr_approval_comment = None
    interviewer_approval_comment = None
    boss_approval_comment = None

    interviews = Interview.get_by_candidate_id(candidate_id)
    if interviews:
        latest_interview = interviews[-1]
        interview_feedback = latest_interview.feedback
        hr_approval_comment = latest_interview.hr_approval_comment
        interviewer_approval_comment = latest_interview.interviewer_approval_comment
        boss_approval_comment = latest_interview.boss_approval_comment

    talent_data = TalentPoolCreate(
        name=candidate.name,
        email=candidate.email,
        phone=candidate.phone,
        category=category,
        status="active",
        job_id=candidate.job_id,
        skills=candidate.skills,
        score=candidate.score,
        source_candidate_id=candidate_id,
        notes=final_notes,
        interview_feedback=interview_feedback,
        hr_approval_comment=hr_approval_comment,
        interviewer_approval_comment=interviewer_approval_comment,
        boss_approval_comment=boss_approval_comment
    )
    result = TalentPool.create(talent_data)
    if not result:
        raise HTTPException(status_code=500, detail="加入人才库失败")
    await manager.broadcast("talent_pool_created", "talent_pool")
    return result


@router.put("/{talent_id}", response_model=TalentPoolResponse)
async def update_talent_pool_record(talent_id: int, talent: TalentPoolUpdate, current_user=Depends(require_access(["hr", "director"]))):
    existing = TalentPool.get_by_id(talent_id)
    if not existing:
        raise HTTPException(status_code=404, detail="人才库记录不存在")
    result = TalentPool.update(talent_id, talent)
    if not result:
        raise HTTPException(status_code=404, detail="更新人才库记录失败")
    await manager.broadcast("talent_pool_updated", "talent_pool")
    return result


@router.put("/{talent_id}/blacklist")
async def blacklist_talent(talent_id: int, reason: str = "", current_user=Depends(require_access(["hr", "director"]))):
    existing = TalentPool.get_by_id(talent_id)
    if not existing:
        raise HTTPException(status_code=404, detail="人才库记录不存在")
    if existing.status == "blacklisted":
        raise HTTPException(status_code=409, detail="该记录已在黑名单中")
    if not reason:
        raise HTTPException(status_code=400, detail="加入黑名单必须填写原因")
    result = TalentPool.update(talent_id, TalentPoolUpdate(status="blacklisted", blacklist_reason=reason))
    await manager.broadcast("talent_pool_updated", "talent_pool")
    return {"message": "已加入黑名单", "talent": result}


@router.put("/{talent_id}/unblacklist")
async def unblacklist_talent(talent_id: int, current_user=Depends(require_access(["hr", "director"]))):
    existing = TalentPool.get_by_id(talent_id)
    if not existing:
        raise HTTPException(status_code=404, detail="人才库记录不存在")
    if existing.status != "blacklisted":
        raise HTTPException(status_code=409, detail="该记录不在黑名单中")
    result = TalentPool.update(talent_id, TalentPoolUpdate(status="active"))
    from app.database import supabase
    supabase.table("talent_pool").update({"blacklist_reason": None}).eq("id", talent_id).execute()
    result = TalentPool.get_by_id(talent_id)
    await manager.broadcast("talent_pool_updated", "talent_pool")
    return {"message": "已移出黑名单", "talent": result}


@router.put("/{talent_id}/hire")
async def hire_talent(talent_id: int, current_user=Depends(require_access(["hr", "director"]))):
    """
    从人才库录用候选人
    1. 更新人才库状态为hired
    2. 创建新的候选人记录（状态：待通知入职）
    3. 关联人才库和候选人记录
    4. 更新原面试记录状态为"待通知入职"
    """
    existing = TalentPool.get_by_id(talent_id)
    if not existing:
        raise HTTPException(status_code=404, detail="人才库记录不存在")

    if existing.status != "active":
        raise HTTPException(status_code=400, detail="只有活跃状态的人才才能录用")

    if existing.category != "hiring_reserve":
        raise HTTPException(status_code=400, detail="只有录用备选人才可以录用")

    if existing.hired_at:
        raise HTTPException(status_code=409, detail="该人才已录用")

    candidate_data = CandidateCreate(
        name=existing.name,
        email=existing.email or f"talent_{existing.id}@talent.pool",
        phone=existing.phone,
        job_id=existing.job_id,
        skills=existing.skills,
        score=existing.score,
        status="待通知入职",
        hr_name=current_user.get("display_name") or current_user.get("username"),
        source_talent_id=talent_id
    )
    new_candidate = Candidate.create(candidate_data)

    if not new_candidate:
        raise HTTPException(status_code=500, detail="创建候选人记录失败")

    result = TalentPool.update(talent_id, TalentPoolUpdate(
        status="hired",
        hired_at=datetime.now()
    ))

    from app.database import supabase
    supabase.table("talent_pool").update({
        "hire_candidate_id": new_candidate.id
    }).eq("id", talent_id).execute()

    if existing.source_candidate_id:
        interviews = Interview.get_by_candidate_id(existing.source_candidate_id)
        if interviews:
            latest_interview = interviews[-1]
            Interview.update(latest_interview.id, InterviewUpdate(result="待通知入职"))
            logger.info(f"已更新原面试记录状态为待通知入职: interview_id={latest_interview.id}, source_candidate_id={existing.source_candidate_id}")
            await manager.broadcast("interview_updated", {"id": latest_interview.id, "candidate_id": existing.source_candidate_id, "result": "待通知入职"})

    logger.info(f"人才库录用成功: talent_id={talent_id}, candidate_id={new_candidate.id}, 操作人={current_user.get('email')}")

    await manager.broadcast("talent_pool_updated", "talent_pool")
    await manager.broadcast("candidate_created", "candidates")

    return {
        "message": "录用成功，已创建候选人记录，状态为待通知入职",
        "talent": result,
        "candidate": new_candidate
    }


@router.post("/{talent_id}/to-candidate")
async def talent_to_candidate(talent_id: int, current_user=Depends(require_access(["hr", "director"]))):
    existing = TalentPool.get_by_id(talent_id)
    if not existing:
        raise HTTPException(status_code=404, detail="人才库记录不存在")
    if existing.category != "hiring_reserve":
        raise HTTPException(status_code=400, detail="仅录用备选人才可转回候选人")

    candidate_data = CandidateCreate(
        name=existing.name,
        email=existing.email or f"unknown_{existing.id}@talent.pool",
        phone=existing.phone,
        job_id=existing.job_id,
        skills=existing.skills,
        score=existing.score,
        status="待筛选"
    )
    new_candidate = Candidate.create(candidate_data)
    if not new_candidate:
        raise HTTPException(status_code=500, detail="转回候选人失败")

    TalentPool.delete(talent_id)
    await manager.broadcast("candidate_created", "candidates")
    await manager.broadcast("talent_pool_updated", "talent_pool")
    return {"message": "已转回候选人", "candidate": new_candidate}


@router.delete("/{talent_id}")
async def delete_talent_pool_record(talent_id: int, current_user=Depends(require_access(["hr", "director"]))):
    existing = TalentPool.get_by_id(talent_id)
    if not existing:
        raise HTTPException(status_code=404, detail="人才库记录不存在")
    if existing.status == "blacklisted":
        raise HTTPException(status_code=400, detail="黑名单记录不可删除，请先移出黑名单")
    success = TalentPool.delete(talent_id)
    if not success:
        raise HTTPException(status_code=404, detail="删除人才库记录失败")
    await manager.broadcast("talent_pool_deleted", "talent_pool")
    return {"message": "人才库记录删除成功"}
