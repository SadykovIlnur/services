from collections.abc import Iterator

import httpx
import pytest
from fastapi.testclient import TestClient

from app.clients.data_service import DataServiceClient
from app.config.config import DataServiceConfig, RetriesConfig
from app.dependencies import get_data_service_client
from app.service import app
from tests.integration.mocks import DataServiceMock


@pytest.fixture
def data_service_config() -> DataServiceConfig:
    """Конфиг интеграции с data-service: без пауз между ретраями."""
    return DataServiceConfig(
        base_url="http://data-service",
        timeout=1.0,
        retries=RetriesConfig(max_attempts=2, delay=0.0),
    )


@pytest.fixture
def data_service_mock() -> DataServiceMock:
    """Мок-ответы data-service."""
    return DataServiceMock()


@pytest.fixture
def client(
    data_service_config: DataServiceConfig,
    data_service_mock: DataServiceMock,
) -> Iterator[TestClient]:
    """TestClient с подменённым data-service."""
    data_service_client = DataServiceClient(
        data_service_config,
        transport=httpx.MockTransport(data_service_mock.handler),
    )
    app.dependency_overrides[get_data_service_client] = (
        lambda: data_service_client
    )
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.pop(get_data_service_client, None)
