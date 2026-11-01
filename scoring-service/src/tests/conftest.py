from unittest.mock import AsyncMock

import pytest

from tests.mocks import fake_aiokafka_producer


@pytest.fixture
def kafka_producer_mock(
    monkeypatch: pytest.MonkeyPatch,
) -> AsyncMock:
    """Подменяет AIOKafkaProducer на AsyncMock."""
    return fake_aiokafka_producer(monkeypatch)
