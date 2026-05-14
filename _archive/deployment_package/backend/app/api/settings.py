from fastapi import APIRouter, HTTPException, Depends
from app.services.settings_service import SettingsService
from app.schemas.settings import Settings
from app.middleware.auth_middleware import require_access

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
