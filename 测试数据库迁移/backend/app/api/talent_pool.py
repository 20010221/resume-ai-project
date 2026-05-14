from fastapi import APIRouter, HTTPException, Depends
from app.models.db_repository import CandidateRepo, InterviewRepo, TalentPoolRepo
from app.models.talent_pool import TalentPoolModel
from app.models.candidate import CandidateModel
from app.schemas.talent_pool import TalentPoolCreate, TalentPoolUpdate, TalentPoolResponse
from app.schemas.candidate import CandidateCreate
from app.middleware.auth_middleware import require_access
from app.websocket_manager import manager
from datetime import datetime
import logging

router = APIRouter()
logger = logging.getLogger(__name__)


def _orm_to_response(t: TalentPoolModel) -> dict:
    return {
        "id": t.id,
        "name": t.name,
        "email": t.email,
        "phone": t.phone,
        "category": t.category,
        "status": t.status,
        "job_id": t.job_id,
        "skills": t.skills,
        "score": t.score,
        "source_candidate_id": t.source_candidate_id,
        "notes": t.notes,
        "blacklist_reason": t.blacklist_reason,
        "interview_feedback": t.interview_feedback,
        "hr_approval_comment": t.hr_approval_comment,
        "interviewer_approval_comment": t.interviewer_approval_comment,
        "boss_approval_comment": t.boss_approval_comment,
        "hired_at": t.hired_at.isoformat() if t.hired_at else None,
        "created_at": t.created_at.isoformat() if t.created_at else None,
        "updated_at": t.updated_at.isoformat() if t.updated_at else None,
    }


@router.get("/stats")
async def get_talent_pool_stats(current_user=Depends(require_access(["director", "hr"]))):
    try:
        stats = await TalentPoolRepo.get_stats()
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
    all_talents = await TalentPoolRepo.get_all()
    result = [_orm_to_response(t) for t in all_talents]
    if category:
        result = [t for t in result if t.get("category") == category]
    if status:
        result = [t for t in result if t.get("status") == status]
    if job_id:
        result = [t for t in result if t.get("job_id") == job_id]
    if skills:
        result = [t for t in result if t.get("skills") and skills.lower() in t["skills"].lower()]
    if score_min is not None:
        result = [t for t in result if t.get("score") is not None and t["score"] >= score_min]
    if score_max is not None:
        result = [t for t in result if t.get("score") is not None and t["score"] <= score_max]
    if name:
        result = [t for t in result if t.get("name") and name.lower() in t["name"].lower()]
    return result


@router.get("/{talent_id}", response_model=TalentPoolResponse)
async def get_talent_pool_detail(talent_id: int, current_user=Depends(require_access(["director", "hr"]))):
    talent = await TalentPoolRepo.get_by_id(talent_id)
    if not talent:
        raise HTTPException(status_code=404, detail="人才库记录不存在")
    return _orm_to_response(talent)


@router.post("/", response_model=TalentPoolResponse)
async def create_talent_pool_record(talent: TalentPoolCreate, current_user=Depends(require_access(["hr", "director"]))):
    data = talent.model_dump(exclude_none=True)
    result = await TalentPoolRepo.create(data)
    if not result:
        raise HTTPException(status_code=500, detail="创建人才库记录失败")
    await manager.broadcast("talent_pool_created", "talent_pool")
    return _orm_to_response(result)


@router.post("/from-candidate/{candidate_id}", response_model=TalentPoolResponse)
async def add_candidate_to_talent_pool(
    candidate_id: int,
    category: str = "hiring_reserve",
    notes: str = None,
    current_user=Depends(require_access(["hr", "director"]))
):
    candidate = await CandidateRepo.get_by_id(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="候选人不存在")

    allowed_statuses = ["面试通过", "面试未通过"]
    if candidate.status not in allowed_statuses:
        raise HTTPException(status_code=400, detail="只有面试完毕的候选人才能转入人才库")

    is_dup = await TalentPoolRepo.check_duplicate(candidate_id, "active")
    if is_dup:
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

    interviews = await InterviewRepo.get_by_candidate_id(candidate_id)
    if interviews:
        latest_interview = interviews[-1]
        interview_feedback = latest_interview.feedback
        hr_approval_comment = getattr(latest_interview, 'hr_approval_comment', None)
        interviewer_approval_comment = getattr(latest_interview, 'interviewer_approval_comment', None)
        boss_approval_comment = getattr(latest_interview, 'boss_approval_comment', None)

    talent_data = {
        "name": candidate.name,
        "email": candidate.email,
        "phone": candidate.phone,
        "category": category,
        "status": "active",
        "job_id": candidate.job_id,
        "skills": candidate.skills,
        "score": candidate.score,
        "source_candidate_id": candidate_id,
        "notes": final_notes,
        "interview_feedback": interview_feedback,
        "hr_approval_comment": hr_approval_comment,
        "interviewer_approval_comment": interviewer_approval_comment,
        "boss_approval_comment": boss_approval_comment
    }
    result = await TalentPoolRepo.create(talent_data)
    if not result:
        raise HTTPException(status_code=500, detail="加入人才库失败")
    await manager.broadcast("talent_pool_created", "talent_pool")
    return _orm_to_response(result)


@router.put("/{talent_id}", response_model=TalentPoolResponse)
async def update_talent_pool_record(talent_id: int, talent: TalentPoolUpdate, current_user=Depends(require_access(["hr", "director"]))):
    existing = await TalentPoolRepo.get_by_id(talent_id)
    if not existing:
        raise HTTPException(status_code=404, detail="人才库记录不存在")
    data = talent.model_dump(exclude_none=True)
    result = await TalentPoolRepo.update(talent_id, data)
    if not result:
        raise HTTPException(status_code=404, detail="更新人才库记录失败")
    await manager.broadcast("talent_pool_updated", "talent_pool")
    return _orm_to_response(result)


@router.put("/{talent_id}/blacklist")
async def blacklist_talent(talent_id: int, reason: str = "", current_user=Depends(require_access(["hr", "director"]))):
    existing = await TalentPoolRepo.get_by_id(talent_id)
    if not existing:
        raise HTTPException(status_code=404, detail="人才库记录不存在")
    if existing.status == "blacklisted":
        raise HTTPException(status_code=409, detail="该记录已在黑名单中")
    if not reason:
        raise HTTPException(status_code=400, detail="加入黑名单必须填写原因")
    result = await TalentPoolRepo.update(talent_id, {"status": "blacklisted", "blacklist_reason": reason})
    await manager.broadcast("talent_pool_updated", "talent_pool")
    return {"message": "已加入黑名单", "talent": _orm_to_response(result) if result else None}


@router.put("/{talent_id}/unblacklist")
async def unblacklist_talent(talent_id: int, current_user=Depends(require_access(["hr", "director"]))):
    existing = await TalentPoolRepo.get_by_id(talent_id)
    if not existing:
        raise HTTPException(status_code=404, detail="人才库记录不存在")
    if existing.status != "blacklisted":
        raise HTTPException(status_code=409, detail="该记录不在黑名单中")
    result = await TalentPoolRepo.update(talent_id, {"status": "active", "blacklist_reason": None})
    result = await TalentPoolRepo.get_by_id(talent_id)
    await manager.broadcast("talent_pool_updated", "talent_pool")
    return {"message": "已移出黑名单", "talent": _orm_to_response(result) if result else None}


@router.put("/{talent_id}/hire")
async def hire_talent(talent_id: int, current_user=Depends(require_access(["hr", "director"]))):
    existing = await TalentPoolRepo.get_by_id(talent_id)
    if not existing:
        raise HTTPException(status_code=404, detail="人才库记录不存在")
    if existing.status != "active":
        raise HTTPException(status_code=400, detail="只有活跃状态的人才才能录用")
    if existing.category != "hiring_reserve":
        raise HTTPException(status_code=400, detail="只有录用备选人才可以录用")
    if existing.hired_at:
        raise HTTPException(status_code=409, detail="该人才已录用")

    result = await TalentPoolRepo.update(talent_id, {"status": "hired", "hired_at": datetime.now().isoformat()})
    await manager.broadcast("talent_pool_updated", "talent_pool")
    return {"message": "录用成功", "talent": _orm_to_response(result) if result else None}


@router.post("/{talent_id}/to-candidate")
async def talent_to_candidate(talent_id: int, current_user=Depends(require_access(["hr", "director"]))):
    existing = await TalentPoolRepo.get_by_id(talent_id)
    if not existing:
        raise HTTPException(status_code=404, detail="人才库记录不存在")
    if existing.category != "hiring_reserve":
        raise HTTPException(status_code=400, detail="仅录用备选人才可转回候选人")

    candidate_data = {
        "name": existing.name,
        "email": existing.email or f"unknown_{existing.id}@talent.pool",
        "phone": existing.phone,
        "job_id": existing.job_id,
        "skills": existing.skills,
        "score": existing.score,
        "status": "待筛选"
    }
    new_candidate = await CandidateRepo.create(candidate_data)
    if not new_candidate:
        raise HTTPException(status_code=500, detail="转回候选人失败")

    await TalentPoolRepo.delete(talent_id)
    await manager.broadcast("candidate_created", "candidates")
    await manager.broadcast("talent_pool_updated", "talent_pool")
    return {"message": "已转回候选人", "candidate_id": new_candidate.id}


@router.delete("/{talent_id}")
async def delete_talent_pool_record(talent_id: int, current_user=Depends(require_access(["hr", "director"]))):
    existing = await TalentPoolRepo.get_by_id(talent_id)
    if not existing:
        raise HTTPException(status_code=404, detail="人才库记录不存在")
    if existing.status == "blacklisted":
        raise HTTPException(status_code=400, detail="黑名单记录不可删除，请先移出黑名单")
    await TalentPoolRepo.delete(talent_id)
    await manager.broadcast("talent_pool_deleted", "talent_pool")
    return {"message": "人才库记录删除成功"}
