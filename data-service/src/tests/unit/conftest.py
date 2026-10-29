from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from app.constants import CLOSED, FULL_TIME, PRIME_CREDIT
from app.schemas.loan_history import LoanHistory
from app.schemas.profile import Profile
from app.storage.in_memory_storage import InMemoryStorage
from tests.constants import VALID_LOAN_ID


@pytest.fixture
def profile_factory():
    """Фикстура-фабрика для создания объектов Profile."""
    def create(**overrides: Any):
        profile: dict[str, Any] = {
            "age": 28,
            "monthly_income": 45_000,
            "employment_type": FULL_TIME,
            "has_property": True,
        }
        profile.update(overrides)
        return Profile(**profile)
    return create


@pytest.fixture
def loan_history_factory():
    """Фикстура-фабрика для создания объектов LoanHistory."""
    def create(**overrides: Any):
        today = datetime.now(tz=UTC).date()
        issue_date = today - timedelta(days=270)
        close_date = issue_date + timedelta(days=90)
        loan_history: dict[str, Any] = {
            "loan_id": VALID_LOAN_ID,
            "product_name": PRIME_CREDIT,
            "amount": 150_000,
            "issue_date": issue_date,
            "term_days": 90,
            "status": CLOSED,
            "close_date": close_date,
        }
        loan_history.update(overrides)
        return LoanHistory(**loan_history)
    return create


@pytest.fixture
def storage() -> InMemoryStorage:
    """Новый экземпляр InMemoryStorage для каждого теста."""
    return InMemoryStorage()
