from unittest.mock import AsyncMock, patch

import pytest
from fastapi import HTTPException, status

from app.api.v1.get_user_data import get_user_data
from app.services.mappers import ProfileStorage
from tests.constants import PHONE


async def test_returns_user_data_response(
    profile_factory, loan_history_factory
) -> None:
    """Возвращает UserDataResponse и вызывает db_storage.get_profile(phone)."""
    storage = ProfileStorage(
        profile=profile_factory(),
        history=[loan_history_factory()],
    )

    with patch("app.api.v1.get_user_data.db_storage") as db_mock:
        db_mock.get_profile = AsyncMock(return_value=storage)
        response = await get_user_data(phone=PHONE)

    db_mock.get_profile.assert_awaited_once_with(PHONE)
    assert response.phone == PHONE
    assert response.profile == storage.profile
    assert response.history == storage.history


async def test_error_404() -> None:
    """HTTPException 404."""
    with patch("app.api.v1.get_user_data.db_storage") as db_mock:
        db_mock.get_profile = AsyncMock(
            side_effect=HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Такого клиента не существует.",
            )
        )

        with pytest.raises(HTTPException) as exception:
            await get_user_data(phone=PHONE)

    assert exception.value.status_code == status.HTTP_404_NOT_FOUND
