# from decimal import Decimal
# from typing import Any

# import pytest

# from app.schemas.product import CreditProduct


# @pytest.fixture
# def credit_product_factory():
#     """Фикстура-фабрика для создания объектов CreditProduct."""
#     def create(**overrides: Any):
#         credit_product: dict[str, Any] = {
#             "name": "MicroLoan",
#             "max_amount": 30_000,
#             "term_days": 30,
#             "interest_rate_daily": Decimal("2.0"),
#         }
#         credit_product.update(overrides)
#         return CreditProduct(**credit_product)
#     return create
