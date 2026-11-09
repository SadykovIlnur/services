from unittest.mock import AsyncMock, patch

from fastapi import status

from app.api.v1.put_user_data import put_user_data
from app.schemas.user_data import UserDataRequest
from tests.constants import PHONE


async def test_new_profile_returns_201(profile_factory) -> None:
    """Новый клиент, статус 201."""
    request = UserDataRequest(
        phone=PHONE, profile=profile_factory(), loan_entry=None
    )

    with patch("app.api.v1.put_user_data.db_storage") as db_mock:
        db_mock.upsert_user_data = AsyncMock(return_value=True)
        response = await put_user_data(request_data=request)

    assert response.status_code == status.HTTP_201_CREATED
    db_mock.upsert_user_data.assert_awaited_once_with(
        phone=PHONE, profile=request.profile, loan_entry=None
    )


async def test_existing_profile_returns_200(profile_factory) -> None:
    """Существующий клиент, статус 200."""
    request = UserDataRequest(
        phone=PHONE, profile=profile_factory(), loan_entry=None
    )

    with patch("app.api.v1.put_user_data.db_storage") as db_mock:
        db_mock.upsert_user_data = AsyncMock(return_value=False)
        response = await put_user_data(request_data=request)

    assert response.status_code == status.HTTP_200_OK
