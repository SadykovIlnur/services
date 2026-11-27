from collections.abc import Iterator

import httpx
import pytest
from fastapi.testclient import TestClient

from app.clients.data_service import DataServiceClient
from app.dependencies import get_data_service_client, get_redis_client
from app.service import app
from tests.mocks import DataServiceMock, FakeRedisClient
from tests.helpers import data_service_config


@pytest.fixture
def data_service_mock() -> DataServiceMock:
    """Мок-ответы data-service."""
    return DataServiceMock()


@pytest.fixture
def fake_redis_client() -> FakeRedisClient:
    """In-memory Redis."""
    return FakeRedisClient()


@pytest.fixture
def client(
    data_service_mock: DataServiceMock,
    fake_redis_client: FakeRedisClient,
) -> Iterator[TestClient]:
    """TestClient с подменённым data-service и Redis."""
    data_service_client = DataServiceClient(
        data_service_config(),
        transport=httpx.MockTransport(data_service_mock.handle),
    )
    app.dependency_overrides[get_data_service_client] = (
        lambda: data_service_client
    )
    app.dependency_overrides[get_redis_client] = lambda: fake_redis_client
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
