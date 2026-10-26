from fastapi import APIRouter, Query

from app.constants import PHONE_PATTERN
from app.schemas.user_data import UserDataResponse
from app.storage.in_memory_storage import in_memory_storage


router = APIRouter(prefix="/user-data", tags=["User Data"])


@router.get("", response_model=UserDataResponse)
async def get_user_data(
    phone: str = Query(
        ...,
        pattern=PHONE_PATTERN,
        description="11 цифр, начинается с 7.",
    ),
) -> UserDataResponse:
    """Возвращает полные данные пользователя: профиль и историю займов."""
    client_profile = await in_memory_storage.get_profile(phone)
    return UserDataResponse(
        phone=phone,
        profile=client_profile.profile,
        history=client_profile.history,
    )
