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

    @pytest.mark.parametrize(
        "field",
        ["phone", "history", "profile"],
    )
    def test_schema_requires_field(
        self,
        data_service_profile_factory,
        field: str,
    ) -> None:
        """Запрещены запросы без обязательного поля."""
        user_data = {
            "phone": PHONE,
            "profile": data_service_profile_factory(),
            "history": [],
        }
        del user_data[field]

        with pytest.raises(ValidationError):
            UserDataResponse(**user_data)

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

    @pytest.mark.parametrize(
        "phone",
        [
            pytest.param("7123456789", id="10_digits"),
            pytest.param("712345678910", id="12_digits"),
            pytest.param("99123456789", id="first_digit_not_7"),
            pytest.param("7qwertyuiop", id="non_digits"),
            pytest.param("", id="no_phone"),
        ],
    )
    def test_user_data_rejects_invalid_phone_data(
        self, data_service_profile_factory, phone: str
    ) -> None:
        """Схема корректно обрабатывает невалидные данные (номер телефона)."""
        with pytest.raises(ValidationError):
            UserDataResponse(
                phone="invalid",
                profile=data_service_profile_factory(),
                history=[],
            )
