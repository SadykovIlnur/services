import pytest
from pydantic import ValidationError

from app.constants import ACCEPTED, REJECTED
from app.schemas.scoring import (
    PioneerScoringRequest,
    RepeaterScoringRequest,
    ScoringResponse
)
from tests.constants import PHONE


class TestPioneerScoringRequest:
    """Корректная работа схемы PioneerScoringRequest."""

    def test_scoring_request_accepts_valid_data(
            self, user_data_factory, credit_product_factory
    ) -> None:
        """Схема корректно принимает валидные данные."""
        request = PioneerScoringRequest(
            user_data=user_data_factory(),
            products=[credit_product_factory()],
        )

        assert len(request.products) == 1
        assert request.user_data.age == 28

    def test_empty_products_allowed(self, user_data_factory) -> None:
        """Разрешены запросы с пустым списком products."""
        request = PioneerScoringRequest(
            user_data=user_data_factory(),
            products=[],
        )

        assert request.products == []

    def test_missing_user_data(self) -> None:
        """Отсутствует обязательное поле."""
        with pytest.raises(ValidationError):
            PioneerScoringRequest(products=[])          # type: ignore[call-arg]

    def test_schema_forbids_extra_field(self, user_data_factory) -> None:
        """Дополнительные поля запрещены."""
        with pytest.raises(ValidationError):
            PioneerScoringRequest(                   # type: ignore[call-arg]
                user_data=user_data_factory(),
                products=[],
                extra_field="extra_field",
            )


class TestRepeaterScoringRequest:
    """Корректная работа схемы RepeaterScoringRequest."""

    def test_repeater_request_accepts_valid_data(
        self, credit_product_factory,
    ) -> None:
        """Схема корректно принимает валидные данные."""
        request = RepeaterScoringRequest(
            phone=PHONE,
            products=[credit_product_factory()],
        )

        assert request.phone == PHONE
        assert len(request.products) == 1

    def test_repeater_empty_products_allowed(self) -> None:
        """Разрешены запросы с пустым списком products."""
        request = RepeaterScoringRequest(
            phone=PHONE,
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
                phone=PHONE,
                products=[credit_product_factory()],
                extra_field="value",
            )

    @pytest.mark.parametrize(
        "phone",
        [
            pytest.param({"phone": "7123456789"}, id="10_digits"),
            pytest.param({"phone": "712345678910"}, id="12_digits"),
            pytest.param({"phone": "99123456789"}, id="first_digit_not_7"),
            pytest.param({"phone": "7qwertyuiop"}, id="non_digits"),
            pytest.param({"phone": ""}, id="no_phone"),
            pytest.param({}, id="missing_field"),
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
