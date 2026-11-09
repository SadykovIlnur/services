from collections.abc import Callable
from typing import Any

import httpx
from unittest.mock import AsyncMock

from app.clients.data_service import DataServiceClient
from app.config.config import DataServiceConfig, RedisConfig
from app.clients.redis_client import RedisClient
from app.schemas.product import CreditProduct

Handler = Callable[[httpx.Request], httpx.Response]


def make_client(
    config: DataServiceConfig, handler: Handler
) -> DataServiceClient:
    """Формирует готовый DataServiceClient с подменённым транспортом."""
    return DataServiceClient(
        config, transport=httpx.MockTransport(handler)
    )


def _make_client(is_repeater: bool) -> AsyncMock:
    """Мок DataServiceClient с заданным ответом user_existance."""
    client = AsyncMock(spec=DataServiceClient)
    client.user_existance.return_value = is_repeater
    return client


def _make_redis(product_list: list[CreditProduct] | None = None) -> AsyncMock:
    """Мок RedisClient."""
    redis = AsyncMock(spec=RedisClient)
    redis.get_products.return_value = product_list
    return redis


def _products_converter(
    raw_products: list[dict[str, Any]]
) -> list[CreditProduct]:
    """Конвертирует сырые словари в список валидированных моделей."""
    return [CreditProduct.model_validate(product) for product in raw_products]


def _make_redis_client(
    redis_config: RedisConfig,
) -> tuple[RedisClient, AsyncMock]:
    """RedisClient с подменённым внутренним Redis-клиентом."""
    client = RedisClient(redis_config)
    inner: AsyncMock = AsyncMock()
    client._client = inner
    return client, inner
