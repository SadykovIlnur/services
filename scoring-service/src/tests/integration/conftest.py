from collections.abc import Iterator
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app.clients.data_service import DataServiceClient
from app.dependencies import get_data_service_client
from app.service import app
from tests.mocks import DataServiceMock, make_client, seed_default_users


@pytest.fixture
def data_service_mock() -> DataServiceMock:
    """Перед каждым тестом наполняется дефолтными пользователями."""
    mock = DataServiceMock()
    seed_default_users(mock)
    return mock


@pytest.fixture
def data_service_client(
    data_service_mock: DataServiceMock
) -> DataServiceClient:
    """HTTP-клиент, направленный в fake data-service."""
    return make_client(data_service_mock)


@pytest.fixture
def client(
    data_service_client: DataServiceClient,
    kafka_producer_mock: AsyncMock,
) -> Iterator[TestClient]:
    """TestClient с подменённым data-service."""
    app.dependency_overrides[get_data_service_client] = (
        lambda: data_service_client
    )
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
