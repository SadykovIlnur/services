from decimal import Decimal


def test_credit_product_accepts_valid_data(credit_product_factory) -> None:
    """Схема корректно принимает валидные данные."""
    credit_product = credit_product_factory()
    assert credit_product.name == "MicroLoan"
    assert credit_product.max_amount == 30_000
    assert credit_product.term_days == 30
    assert credit_product.interest_rate_daily == Decimal("2.0")


def test_float_to_decimal(credit_product_factory) -> None:
    """Float конвертируется в Decimal."""
    credit_product = credit_product_factory(interest_rate_daily=2.5)
    assert isinstance(credit_product.interest_rate_daily, Decimal)
