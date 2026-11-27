from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any, Callable
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.clients.antifraud_service import AntifraudServiceClient
from app.clients.data_service import DataServiceClient
from app.clients.kafka_producer import KafkaProducerClient
from app.constants import (
    ADVANTAGE_PLUS,
    ANTIFRAUD_PASSED,
    ANTIFRAUD_REJECTED,
    CLOSED,
    FULL_TIME,
    KAFKA_MESSAGE_VERSION,
    MICRO_LOAN,
    PIONEER_ACCEPTED
)
from app.schemas.antifraud_service import AntifraudResponse
from app.schemas.credit_client import DataServiceProfile, UserData
from app.schemas.credit_history import CreditHistory
from app.schemas.product import CreditProduct
from app.schemas.kafka_message import KafkaMessage
from app.config.config import AppConfig, KafkaConfig, load_config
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


@pytest.fixture
def kafka_message_factory(credit_history_factory):
    """Фикстура-фабрика для создания объектов KafkaMessage."""
    def create(**overrides: Any) -> KafkaMessage:
        message: dict[str, Any] = {
            "version": KAFKA_MESSAGE_VERSION,
            "occurred_at": datetime.now(tz=UTC),
            "phone": PHONE,
            "event": PIONEER_ACCEPTED,
            "profile": None,
            "history_entry": credit_history_factory(
                status="open", close_date=None
            ),
        }
        message.update(overrides)
        return KafkaMessage(**message)
    return create


@pytest.fixture
def mock_kafka_producer() -> MagicMock:
    """Мок Kafka-producer с асинхронным send."""
    producer = MagicMock(spec=KafkaProducerClient)
    producer.send = AsyncMock(return_value=None)
    return producer


@pytest.fixture
def mock_data_service_client() -> MagicMock:
    """Мок HTTP-клиента data-service."""
    client = MagicMock(spec=DataServiceClient)
    client.get_user_data = AsyncMock(return_value=None)
    return client


@pytest.fixture
def mock_antifraud_service_client() -> MagicMock:
    """Мок HTTP-клиента antifraud-service (по умолчанию passed)."""

    client = MagicMock(spec=AntifraudServiceClient)
    client.check_pioneer = AsyncMock(
        return_value=AntifraudResponse(decision=ANTIFRAUD_PASSED, reasons=[])
    )
    client.check_repeater = AsyncMock(
        return_value=AntifraudResponse(decision=ANTIFRAUD_PASSED, reasons=[])
    )
    return client


@pytest.fixture
def kafka_message(
    kafka_message_factory: Callable[..., KafkaMessage]
) -> KafkaMessage:
    """Валидное Kafka-сообщение для тестов."""
    return kafka_message_factory()


@pytest.fixture(scope="session")
def app_config() -> AppConfig:
    """Конфигурация тестового окружения (из config/test.yaml)."""
    return load_config(env="test")


@pytest.fixture
def kafka_config(app_config: AppConfig) -> KafkaConfig:
    """Тестовый конфиг Kafka."""
    return app_config.kafka
