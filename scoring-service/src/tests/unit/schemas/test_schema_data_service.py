import pytest
from pydantic import ValidationError

from app.schemas.data_service import UserDataRequest, UserDataResponse
from tests.constants import PHONE


class TestUserDataRequest:
    """Корректная работа схемы UserDataRequest."""

    def test_without_loan_entry_allowed(
        self, data_service_profile_factory
    ) -> None:
        """Разрешены запросы без loan_entry."""
        request = UserDataRequest(
            phone=PHONE,
            profile=data_service_profile_factory(),
        )

        assert request.loan_entry is None
        assert request.profile is not None

    def test_without_profile_allowed(self, credit_history_factory) -> None:
        """Разрешены запросы без profile."""
        request = UserDataRequest(
            phone=PHONE,
            loan_entry=credit_history_factory(),
        )

        assert request.profile is None
        assert request.loan_entry is not None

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
    def test_data_request_rejects_invalid_phone_data(self, phone: str) -> None:
        """Схема корректно обрабатывает невалидные данные (номер телефона)."""
        with pytest.raises(ValidationError):
            UserDataRequest(phone=phone)

    def test_schema_forbids_additional_field(self) -> None:
        """Дополнительные поля запрещены."""
        with pytest.raises(ValidationError):
            UserDataRequest(
                phone=PHONE,
                extra_field="extra_field",  # type: ignore[call-arg]
            )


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
