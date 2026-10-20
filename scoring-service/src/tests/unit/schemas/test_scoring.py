from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.constants import ACCEPTED, REJECTED, FULL_TIME
from app.schemas.credit_client import UserData
from app.schemas.product import CreditProduct
from app.schemas.scoring import ScoringRequest, ScoringResponse


def test_scoring_request_accepts_valid_data(
        user_data_factory, credit_product_factory
) -> None:
    """Схема корректно принимает валидные данные."""
    request = ScoringRequest(
        user_data=user_data_factory(),
        products=[credit_product_factory()],
    )
    assert len(request.products) == 1
    assert request.user_data.age == 28


def test_empty_products_allowed(user_data_factory) -> None:
    """Разрешены запросы с пустым списком products."""
    request = ScoringRequest(
        user_data=user_data_factory(),
        products=[],
    )
    assert request.products == []


def test_missing_user_data() -> None:
    """Отсутствует обязательное поле."""
    with pytest.raises(ValidationError):
        ScoringRequest(products=[])          # type: ignore[call-arg]


def test_accepted_scoring_response(credit_product_factory) -> None:
    """Проверяет создание ScoringResponse с решением accepted."""
    credit_product = credit_product_factory()
    response = ScoringResponse(decision=ACCEPTED, product=credit_product)
    assert response.decision == ACCEPTED
    assert response.product == credit_product


def test_rejected_scoring_response() -> None:
    """Проверяет создание ScoringResponse с решением rejected."""
    response = ScoringResponse(decision=REJECTED, product=None)
    assert response.decision == REJECTED
    assert response.product is None


def test_invalid_decision() -> None:
    """Отклоняет создание ScoringResponse без решения accepted/rejected."""
    with pytest.raises(ValidationError):
        ScoringResponse(decision="decision", product=None)  # type: ignore[arg-type]
