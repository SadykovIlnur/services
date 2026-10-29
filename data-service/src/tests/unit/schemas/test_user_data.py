import pytest
from pydantic import ValidationError

from app.constants import PRIME_CREDIT
from app.schemas.loan_history import LoanRequestData
from app.schemas.user_data import UserDataRequest, UserDataResponse
from tests.constants import PHONE, VALID_LOAN_ID


class TestUserDataRequest:
    """Корректная работа схемы UserDataRequest."""

    def test_data_request_accepts_valid_data(self, profile_factory) -> None:
        """Схема корректно принимает валидные данные."""
        request = UserDataRequest(
            phone=PHONE,
            profile=profile_factory(),
            loan_entry=LoanRequestData(loan_id=VALID_LOAN_ID),
        )

        assert request.profile is not None
        assert request.loan_entry is not None

    def test_without_loan_entry_allowed(self, profile_factory) -> None:
        """Разрешены запросы без loan_entry."""
        request = UserDataRequest(
            phone=PHONE, profile=profile_factory()
        )

        assert request.profile is not None
        assert request.loan_entry is None

    def test_without_profile_allowed(self) -> None:
        """Разрешены запросы без profile."""
        request = UserDataRequest(
            phone=PHONE,
            loan_entry=LoanRequestData(loan_id=VALID_LOAN_ID),
        )

        assert request.profile is None
        assert request.loan_entry is not None

    def test_missing_both_fields(self) -> None:
        """Невалидный запрос с отсутствующими полями profile и loan_entry."""
        with pytest.raises(ValidationError):
            UserDataRequest(phone=PHONE)

    def test_data_request_accepts_valid_phone_data(
        self, profile_factory
    ) -> None:
        """Схема корректно принимает валидные данные (номер телефона)."""
        request = UserDataRequest(
            phone=PHONE, profile=profile_factory()
        )

        assert request.phone == PHONE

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
    def test_data_request_rejects_invalid_phone_data(
        self, profile_factory, phone
    ) -> None:
        """Схема корректно обрабатывает невалидные данные (номер телефона)."""
        with pytest.raises(ValidationError):
            UserDataRequest(
                phone=phone, profile=profile_factory()
            )

    def test_schema_forbids_additional_field(self, profile_factory) -> None:
        """Дополнительные поля запрещены."""
        with pytest.raises(ValidationError):
            UserDataRequest(
                phone=PHONE,
                profile=profile_factory(),
                extra_field="extra_field",  # type: ignore[call-arg]
            )


class TestUserDataResponse:
    """Корректная работа схемы UserDataResponse."""

    def test_valid_response(
        self, profile_factory, loan_history_factory
    ) -> None:
        """Схема корректно возвращает валидный ответ."""
        response = UserDataResponse(
            phone=PHONE,
            profile=profile_factory(),
            history=[loan_history_factory()],
        )

        assert response.phone == PHONE
        assert len(response.history) == 1
        assert response.history[0].product_name == PRIME_CREDIT

    def test_empty_history_valid(self, profile_factory) -> None:
        """Схема корректно возвращает валидный ответ с пустой историей."""
        response = UserDataResponse(
            phone=PHONE,
            profile=profile_factory(),
            history=[],
        )

        assert response.phone == PHONE
        assert response.history == []

    def test_schema_forbids_extra_field(self, profile_factory) -> None:
        """Дополнительные поля запрещены."""
        with pytest.raises(ValidationError):
            UserDataResponse(
                phone=PHONE,
                profile=profile_factory(),
                history=[],
                extra_field="extra_field",  # type: ignore[call-arg]
            )
