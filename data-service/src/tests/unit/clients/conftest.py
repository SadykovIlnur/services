from unittest.mock import AsyncMock

import pytest

from app.clients.kafka_consumer import KafkaConsumerClient
from app.config.config import AppConfig, KafkaConfig, load_config
from app.services.kafka_event_service import KafkaEventService


@pytest.fixture(scope="session")
def app_config() -> AppConfig:
    """Конфигурация тестового окружения (из config/test.yaml)."""
    return load_config(env="test")


@pytest.fixture
def kafka_config(app_config: AppConfig) -> KafkaConfig:
    """Тестовый конфиг Kafka."""
    return app_config.kafka


@pytest.fixture
def consumer_client(
    kafka_config: KafkaConfig, kafka_event_service_mock: AsyncMock
) -> KafkaConsumerClient:
    """Клиент консьюмера с тестовым конфигом и мок-хранилищем."""
    return KafkaConsumerClient(kafka_config, kafka_event_service_mock)


@pytest.fixture
def kafka_event_service_mock() -> AsyncMock:
    """Мок KafkaEventService. Делает make_kafka_message_event асинхронным."""
    return AsyncMock(spec=KafkaEventService)
