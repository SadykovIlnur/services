from typing import Any

from fastapi import APIRouter

from app.services.db_storage import db_storage


router = APIRouter(prefix="/user-data", tags=["User Data"])


@router.get("/_debug/profiles", include_in_schema=False)
async def get_profiles_base() -> dict[str, Any]:
    """
    Возвращает список профилей с кредитной историей, сохраненных в памяти.
    Временный debug-endpoint.
    """
    profiles = await db_storage.get_all_profiles()
    return {
        phone: {
            "profile": profile_storage.profile.model_dump(),
            "history": [
                record.model_dump() for record in profile_storage.history
            ],
        }
        for phone, profile_storage in profiles.items()
    }
