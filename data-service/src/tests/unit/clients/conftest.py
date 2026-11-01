import pytest

from app.clients.kafka_consumer import KafkaConsumerClient
from app.config.config import AppConfig, KafkaConfig, load_config
from app.storage.in_memory_storage import InMemoryStorage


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
    kafka_config: KafkaConfig, storage: InMemoryStorage
) -> KafkaConsumerClient:
    """Клиент консьюмера с тестовым конфигом и хранилищем."""
    return KafkaConsumerClient(kafka_config, storage)
