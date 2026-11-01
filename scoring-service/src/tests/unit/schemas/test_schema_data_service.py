import pytest
from pydantic import ValidationError

from app.schemas.data_service import UserDataResponse
from tests.constants import PHONE


class TestUserDataResponse:
    """Корректная работа схемы UserDataResponse."""

    def test_empty_history_valid(self, data_service_profile_factory) -> None:
        """Схема корректно возвращает валидный ответ с пустой историей."""
        response = UserDataResponse(
            phone=PHONE,
            profile=data_service_profile_factory(),
            history=[],
        )

        assert response.phone == PHONE
        assert response.history == []

    def test_without_profile_not_allowed(self) -> None:
        """Запрещены запросы без profile."""
        with pytest.raises(ValidationError):
            UserDataResponse(phone=PHONE, history=[])  # type: ignore[call-arg]

    def test_schema_forbids_extra_field(
        self, data_service_profile_factory
    ) -> None:
        """Дополнительные поля запрещены."""
        with pytest.raises(ValidationError):
            UserDataResponse(
                phone=PHONE,
                profile=data_service_profile_factory(),
                history=[],
                extra_field="extra_field",  # type: ignore[call-arg]
            )
