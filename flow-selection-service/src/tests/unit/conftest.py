from decimal import Decimal
from typing import Any

import pytest

from app.config.config import DataServiceConfig, RetriesConfig, RedisConfig
from app.schemas.product import CreditProduct


@pytest.fixture
def credit_product_factory():
    """Фикстура-фабрика для создания объектов CreditProduct."""
    def create(**overrides: Any):
        credit_product: dict[str, Any] = {
            "name": "MicroLoan",
            "max_amount": 30_000,
            "term_days": 30,
            "interest_rate_daily": Decimal("2.0"),
        }
        credit_product.update(overrides)
        return CreditProduct(**credit_product)
    return create


@pytest.fixture
def config() -> DataServiceConfig:
    """Конфиг клиента: 3 попытки, нулевая пауза."""
    return DataServiceConfig(
        base_url="http://data-service",
        timeout=1.0,
        retries=RetriesConfig(max_attempts=3, delay=0.0),
    )


@pytest.fixture
def redis_config() -> RedisConfig:
    return RedisConfig(
        url="redis://localhost:6379/0",
        ttl=60,
        timeout=2.0,
    )
