from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.constants import PRIME_CREDIT


def test_credit_product_accepts_valid_data(credit_product_factory) -> None:
    """Схема корректно принимает валидные данные."""
    credit_product = credit_product_factory()
    assert credit_product.name == PRIME_CREDIT
    assert credit_product.max_amount == 30_000
    assert credit_product.term_days == 30
    assert credit_product.interest_rate_daily == Decimal("2.0")


def test_float_to_decimal(credit_product_factory) -> None:
    """Float конвертируется в Decimal."""
    credit_product = credit_product_factory(interest_rate_daily=2.5)
    assert isinstance(credit_product.interest_rate_daily, Decimal)


def test_string_to_decimal(credit_product_factory) -> None:
    """Str конвертируется в Decimal."""
    credit_product = credit_product_factory(interest_rate_daily="2.5")
    assert isinstance(credit_product.interest_rate_daily, Decimal)


def test_credit_product_rejects_invalid_max_amount_data(
    credit_product_factory
) -> None:
    """Схема корректно обрабатывает невалидные данные (max_amount)."""
    with pytest.raises(ValidationError):
        credit_product_factory(max_amount=-10_000)


def test_credit_product_rejects_invalid_term_days_data(
    credit_product_factory
) -> None:
    """Схема корректно обрабатывает невалидные данные (term_days)."""
    with pytest.raises(ValidationError):
        credit_product_factory(term_days=-10_000)
