from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

import pytest

from app.constants import ADVANTAGE_PLUS, CLOSED, FULL_TIME, MICRO_LOAN
from app.schemas.credit_client import DataServiceProfile, UserData
from app.schemas.credit_history import CreditHistory
from app.schemas.product import CreditProduct
from tests.constants import PHONE


@pytest.fixture
def user_data_factory():
    """Фикстура-фабрика для создания объектов UserData."""
    def create(**overrides: Any):
        user_data: dict[str, Any] = {
            "phone": PHONE,
            "age": 28,
            "monthly_income": 45_000,
            "employment_type": FULL_TIME,
            "has_property": True,
        }
        user_data.update(overrides)
        return UserData(**user_data)
    return create


@pytest.fixture
def credit_product_factory():
    """Фикстура-фабрика для создания объектов CreditProduct."""
    def create(**overrides: Any):
        credit_product: dict[str, Any] = {
            "name": MICRO_LOAN,
            "max_amount": 30_000,
            "term_days": 30,
            "interest_rate_daily": Decimal("2.0"),
        }
        credit_product.update(overrides)
        return CreditProduct(**credit_product)
    return create


@pytest.fixture
def credit_history_factory():
    """Фикстура-фабрика для создания объектов CreditHistory."""
    def create(**overrides: Any):
        today = datetime.now(tz=UTC).date()
        default_issue_date = today - timedelta(days=100)
        default_close_date = today - timedelta(days=75)
        credit_history: dict[str, Any] = {
            "loan_id": "loan_79123456789_20240115120000",
            "product_name": ADVANTAGE_PLUS,
            "amount": 100_000,
            "issue_date": default_issue_date,
            "term_days": 30,
            "status": CLOSED,
            "close_date": default_close_date,
        }
        credit_history.update(overrides)
        return CreditHistory(**credit_history)
    return create


@pytest.fixture
def data_service_profile_factory():
    """Фикстура-фабрика для создания объектов DataServiceProfile."""
    def create(**overrides: Any) -> DataServiceProfile:
        profile: dict[str, Any] = {
            "age": 28,
            "monthly_income": 45_000,
            "employment_type": FULL_TIME,
            "has_property": True,
        }
        profile.update(overrides)
        return DataServiceProfile(**profile)
    return create
