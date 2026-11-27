import pytest
from pydantic import ValidationError

from app.constants import FULL_TIME, PASSED, REJECTED
from app.schemas.antifraud import (
    AntifraudResponse,
    PioneerAntifraudRequest,
    RepeaterAntifraudRequest,
)
from tests.constants import PHONE
from tests.helpers import make_profile, make_user_data


class TestPioneerAntifraudRequest:
    """Корректная работа схемы PioneerAntifraudRequest."""

    def test_pioneer_antifraud_request_accepts_valid_data(
        self,
        user_data_factory,
    ) -> None:
        """Схема корректно принимает валидные данные."""
        request = PioneerAntifraudRequest(user_data=user_data_factory())

        assert request.user_data.phone == PHONE
        assert request.user_data.age == 28
        assert request.user_data.monthly_income == 45_000
        assert request.user_data.employment_type == FULL_TIME
        assert request.user_data.has_property is True

    def test_pioneer_antifraud_request_extra_field_forbidden(
        self,
        user_data_factory,
    ) -> None:
        """Схема корректно обрабатывает(запрещает) дополнительные поля."""
        with pytest.raises(ValidationError):
            PioneerAntifraudRequest.model_validate(
                {
                    "user_data": user_data_factory().model_dump(),
                    "extra_field": "extra_field",
                }
            )

    def test_pioneer_antifraud_request_requires_user_data(self) -> None:
        """Поле user_data обязательно."""
        with pytest.raises(ValidationError):
            PioneerAntifraudRequest.model_validate({})

    def test_pioneer_antifraud_request_rejects_invalid_nested_user_data(
        self
    ) -> None:
        """Невалидный вложенный user_data."""
        with pytest.raises(ValidationError):
            PioneerAntifraudRequest.model_validate(
                {"user_data": make_user_data(age=-1)}
            )


class TestRepeaterAntifraudRequest:
    """Корректная работа схемы RepeaterAntifraudRequest."""

    def test_repeater_antifraud_request_accepts_valid_data(
        self,
        data_service_profile_factory,
    ) -> None:
        """Схема корректно принимает валидные данные."""
        request = RepeaterAntifraudRequest(
            phone=PHONE,
            current_profile=data_service_profile_factory(),
        )

        assert request.phone == PHONE
        assert request.current_profile.age == 28
        assert request.current_profile.monthly_income == 45_000
        assert request.current_profile.employment_type == FULL_TIME
        assert request.current_profile.has_property is True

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
    def test_schema_rejects_invalid_phone_data(
        self,
        data_service_profile_factory,
        phone: str,
    ) -> None:
        """Схема отклоняет невалидный phone."""
        with pytest.raises(ValidationError):
            RepeaterAntifraudRequest.model_validate(
                {
                    "phone": phone,
                    "current_profile": (
                        data_service_profile_factory().model_dump()
                    ),
                }
            )

    def test_repeater_antifraud_request_extra_field_forbidden(
        self,
        data_service_profile_factory,
    ) -> None:
        """Схема корректно обрабатывает(запрещает) дополнительные поля."""
        with pytest.raises(ValidationError):
            RepeaterAntifraudRequest.model_validate(
                {
                    "phone": PHONE,
                    "current_profile": (
                        data_service_profile_factory().model_dump()
                    ),
                    "extra_field": "extra_field",
                }
            )

    def test_repeater_antifraud_request_requires_current_profile(self) -> None:
        """Поле current_profile обязательно."""
        with pytest.raises(ValidationError):
            RepeaterAntifraudRequest.model_validate({"phone": PHONE})

    def test_repeater_antifraud_request_requires_phone(self) -> None:
        """Поле phone обязательно."""
        with pytest.raises(ValidationError):
            RepeaterAntifraudRequest.model_validate(
                {"current_profile": make_profile()}
            )

    def test_repeater_antifraud_request_rejects_invalid_nested_current_profile(self) -> None:
        """Невалидный вложенный current_profile."""
        with pytest.raises(ValidationError):
            RepeaterAntifraudRequest.model_validate(
                {
                    "phone": PHONE,
                    "current_profile": make_profile(age=-1),
                }
            )


class TestAntifraudResponse:
    """Корректная работа схемы AntifraudResponse."""

    def test_antifraud_response_passed(self) -> None:
        """AntifraudResponse корректно описывает PASSED."""
        response = AntifraudResponse(decision=PASSED, reasons=[])

        assert response.decision == PASSED
        assert response.reasons == []

    def test_antifraud_response_rejected(self) -> None:
        """AntifraudResponse корректно описывает REJECTED."""
        response = AntifraudResponse(decision=REJECTED, reasons=["reasons"])

        assert response.decision == REJECTED
        assert response.reasons == ["reasons"]

    def test_antifraud_response_rejects_invalid_decision(self) -> None:
        """Схема корректно обрабатывает невалидные данные (decision)."""
        with pytest.raises(ValidationError):
            AntifraudResponse.model_validate(
                {"decision": "decision", "reasons": []}
            )

    def test_antifraud_response_from_attributes(self) -> None:
        """AntifraudResponse валидируется из объекта (from_attributes)."""

        class Dummy:
            decision = PASSED
            reasons: list[str] = []

        response = AntifraudResponse.model_validate(Dummy())

        assert response.decision == PASSED
        assert response.reasons == []

    def test_antifraud_response_extra_field_forbidden(self) -> None:
        """Схема корректно обрабатывает(запрещает) дополнительные поля."""
        with pytest.raises(ValidationError):
            AntifraudResponse.model_validate(
                {
                    "decision": PASSED,
                    "reasons": [],
                    "extra_field": "extra_field",
                }
            )

    def test_antifraud_response_requires_reasons(self) -> None:
        """Поле reasons обязательно."""
        with pytest.raises(ValidationError):
            AntifraudResponse.model_validate({"decision": PASSED})

    def test_antifraud_response_requires_decision(self) -> None:
        """Поле decision обязательно."""
        with pytest.raises(ValidationError):
            AntifraudResponse.model_validate({"reasons": []})

    def test_antifraud_response_reasons_must_be_list(self) -> None:
        """reasons должен быть списком."""
        with pytest.raises(ValidationError):
            AntifraudResponse.model_validate(
                {"decision": PASSED, "reasons": "str"}
            )

    def test_antifraud_response_reasons_items_must_be_strings(self) -> None:
        """Элементы reasons должны быть строками."""
        with pytest.raises(ValidationError):
            AntifraudResponse.model_validate(
                {"decision": PASSED, "reasons": [1, 2]}
            )
