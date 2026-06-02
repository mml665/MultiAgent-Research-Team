"""App configuration API routes."""

from fastapi import APIRouter
from api.models import AppConfig
import db

router = APIRouter(prefix="/api/config", tags=["config"])


@router.get("", response_model=AppConfig)
async def get_config():
    """Get persisted app configuration."""
    return AppConfig(**db.get_config())


@router.put("", response_model=AppConfig)
async def update_config(config: AppConfig):
    """Update persisted app configuration."""
    return AppConfig(**db.update_config(config.model_dump()))
