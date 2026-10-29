import pytest

from app.config.config import DataServiceConfig, RetriesConfig


@pytest.fixture
def config() -> DataServiceConfig:
    """Конфиг клиента: 3 попытки, нулевая пауза."""
    return DataServiceConfig(
        base_url="http://data-service",
        timeout=1.0,
        retries=RetriesConfig(max_attempts=3, delay=0.0),
    )
