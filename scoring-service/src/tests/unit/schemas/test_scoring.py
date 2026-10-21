import pytest
from pydantic import ValidationError

from app.constants import ACCEPTED, REJECTED
from app.schemas.scoring import (
    PionerScoringRequest,
    RepeaterScoringRequest,
    ScoringResponse
)


class TestPionerScoringRequest:
    """Корректная работа схемы PionerScoringRequest."""

    def test_scoring_request_accepts_valid_data(
            self, user_data_factory, credit_product_factory
    ) -> None:
        """Схема корректно принимает валидные данные."""
        request = PionerScoringRequest(
            user_data=user_data_factory(),
            products=[credit_product_factory()],
        )
        assert len(request.products) == 1
        assert request.user_data.age == 28

    def test_empty_products_allowed(self, user_data_factory) -> None:
        """Разрешены запросы с пустым списком products."""
        request = PionerScoringRequest(
            user_data=user_data_factory(),
            products=[],
        )
        assert request.products == []

    def test_missing_user_data(self) -> None:
        """Отсутствует обязательное поле."""
        with pytest.raises(ValidationError):
            PionerScoringRequest(products=[])          # type: ignore[call-arg]

    def test_schema_forbids_extra_field(self, user_data_factory) -> None:
        """Дополнительные поля запрещены."""
        with pytest.raises(ValidationError):
            PionerScoringRequest(                   # type: ignore[call-arg]
                user_data=user_data_factory(),
                products=[],
                extra_field="value",
            )


class TestRepeaterScoringRequest:
    """Корректная работа схемы RepeaterScoringRequest."""

    def test_repeater_request_accepts_valid_data(
        self, credit_product_factory,
    ) -> None:
        """Схема корректно принимает валидные данные."""
        request = RepeaterScoringRequest(
            phone="79123456789",
            products=[credit_product_factory()],
        )
        assert request.phone == "79123456789"
        assert len(request.products) == 1

    def test_repeater_empty_products_allowed(self, user_data_factory) -> None:
        """Разрешены запросы с пустым списком products."""
        request = RepeaterScoringRequest(
            phone="79123456789",
            products=[],
        )
        assert request.products == []

    def test_missing_phone_data(self) -> None:
        """Отсутствует обязательное поле."""
        with pytest.raises(ValidationError):
            RepeaterScoringRequest(products=[])     # type: ignore[call-arg]

    def test_schema_forbids_additional_field(
        self, credit_product_factory
    ) -> None:
        """Дополнительные поля запрещены."""
        with pytest.raises(ValidationError):
            RepeaterScoringRequest(                 # type: ignore[call-arg]
                phone="79123456789",
                products=[credit_product_factory()],
                extra_field="value",
            )

    @pytest.mark.parametrize(
            "phone",
            [
                "7123456789",     # 10 цифр
                "712345678910",   # 12 цифр
                "99123456789",    # первая цифра не 7
                "7qwertyuiop",
                "7 9123456789",
                "",
            ],
        )
    def test_phone_rejects_invalid_phone_data(
        self, credit_product_factory, phone: str,
    ) -> None:
        """Схема корректно обрабатывает невалидные данные (номер телефона)."""
        with pytest.raises(ValidationError):
            RepeaterScoringRequest(
                phone=phone,
                products=[credit_product_factory()],
            )


class TestScoringResponse:
    """Корректная работа схемы ScoringResponse."""

    def test_accepted_scoring_response(self, credit_product_factory) -> None:
        """Проверяет создание ScoringResponse с решением accepted."""
        credit_product = credit_product_factory()
        response = ScoringResponse(decision=ACCEPTED, product=credit_product)
        assert response.decision == ACCEPTED
        assert response.product == credit_product

    def test_rejected_scoring_response(self) -> None:
        """Проверяет создание ScoringResponse с решением rejected."""
        response = ScoringResponse(decision=REJECTED, product=None)
        assert response.decision == REJECTED
        assert response.product is None

    def test_invalid_decision(self) -> None:
        """Отклоняет создание ScoringResponse без решения accepted/rejected."""
        with pytest.raises(ValidationError):
            ScoringResponse(decision="decision", product=None)  # type: ignore[arg-type]

    def test_invalid_product(self) -> None:
        """Отклоняет создание ScoringResponse с invalid значением в product."""
        with pytest.raises(ValidationError):
            ScoringResponse(
                decision=ACCEPTED,
                product={                           # type: ignore[arg-type]
                    "name": "MicroLoan",
                    "max_amount": -1,
                    "term_days": 30,
                    "interest_rate_daily": "2.0",
                },
            )

    def test_scoring_response_requires_product(self) -> None:
        """Поле product обязательно, даже если None."""
        with pytest.raises(ValidationError):
            ScoringResponse(decision=ACCEPTED)       # type: ignore[call-arg]
