from fastapi import APIRouter, HTTPException, Depends
from app.services.settings_service import SettingsService
from app.schemas.settings import Settings, ScoringCriteria
from app.middleware.auth_middleware import require_access, require_roles

router = APIRouter()
settings_service = SettingsService()


@router.get("/", response_model=Settings)
async def get_settings(current_user=Depends(require_access(["director"]))):
    try:
        settings = settings_service.get_settings()
        return settings
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/", response_model=Settings)
async def save_settings(settings: Settings, current_user=Depends(require_access(["director"]))):
    try:
        settings_dict = settings.model_dump()
        updated_settings = settings_service.save_settings(settings_dict)
        return updated_settings
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/scoring-criteria")
async def get_scoring_criteria(current_user=Depends(require_access(["director", "hr", "boss"]))):
    try:
        return settings_service.get_scoring_criteria()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/scoring-criteria")
async def save_scoring_criteria(criteria: ScoringCriteria, current_user=Depends(require_roles(["director", "boss"]))):
    try:
        criteria_dict = criteria.model_dump()
        result = settings_service.save_scoring_criteria(criteria_dict)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
