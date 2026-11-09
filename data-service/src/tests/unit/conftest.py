from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

import pytest
from unittest.mock import MagicMock

from app.constants import (
    CLOSED,
    FULL_TIME,
    KAFKA_MESSAGE_VERSION,
    PIONEER_ACCEPTED,
    PRIME_CREDIT
)
from app.db.session import DBDependency
from app.schemas.kafka_message import KafkaMessage
from app.schemas.loan_history import LoanHistory
from app.schemas.product import ProductResponse
from app.schemas.profile import Profile
from app.services.db_storage import DBStorage
from app.services.kafka_event_service import KafkaEventService
from tests.constants import PHONE, VALID_LOAN_ID
from tests.unit.helpers import (
    make_async_session_mock,
    make_session_factory_mock,
)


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
def kafka_message_factory(loan_history_factory):
    """Фикстура-фабрика для создания объектов KafkaMessage."""
    def create(**overrides: Any) -> KafkaMessage:
        message: dict[str, Any] = {
            "version": KAFKA_MESSAGE_VERSION,
            "occurred_at": datetime.now(tz=UTC),
            "phone": PHONE,
            "event": PIONEER_ACCEPTED,
            "profile": None,
            "history_entry": loan_history_factory(
                status="open", close_date=None
            ),
        }
        message.update(overrides)
        return KafkaMessage(**message)
    return create


@pytest.fixture
def profile_model_factory():
    """Фикстура-фабрика ORM-модели профиля (MagicMock)."""
    def create(**overrides: Any):
        model = MagicMock()
        defaults: dict[str, Any] = {
            "age": 28,
            "monthly_income": 45_000,
            "employment_type_name": FULL_TIME,
            "has_property": True,
            "loans": [],
        }
        defaults.update(overrides)
        for name, value in defaults.items():
            setattr(model, name, value)
        return model
    return create


@pytest.fixture
def loan_history_model_factory():
    """Фикстура-фабрика ORM-модели займа (MagicMock)."""
    def create(**overrides: Any):
        model = MagicMock()
        defaults: dict[str, Any] = {
            "loan_id": VALID_LOAN_ID,
            "product_name": PRIME_CREDIT,
            "amount": 150_000,
            "issue_date": datetime(2025, 1, 1, tzinfo=UTC),
            "term_days": 90,
            "status_name": CLOSED,
            "close_date": datetime(2025, 10, 1, tzinfo=UTC),
        }
        defaults.update(overrides)
        for name, value in defaults.items():
            setattr(model, name, value)
        return model
    return create


@pytest.fixture
def credit_product_factory():
    """Фикстура-фабрика для создания объектов CreditProduct."""
    def create(**overrides: Any):
        credit_product: dict[str, Any] = {
            "name": PRIME_CREDIT,
            "max_amount": 30_000,
            "term_days": 30,
            "interest_rate_daily": Decimal("2.0"),
        }
        credit_product.update(overrides)
        return ProductResponse(**credit_product)
    return create


@pytest.fixture
def session_mock() -> MagicMock:
    """Мок AsyncSession."""
    return make_async_session_mock()


@pytest.fixture
def service(session_mock: MagicMock) -> KafkaEventService:
    """Сервис с мок-фабрикой сессий."""
    return KafkaEventService(make_session_factory_mock(session_mock))


@pytest.fixture
def db_storage(session_mock: MagicMock) -> DBStorage:
    """DBStorage поверх мок-фабрики сессий."""
    dependency = MagicMock(spec=DBDependency)
    dependency.session_factory = make_session_factory_mock(session_mock)
    return DBStorage(dependency)
