import json
from decimal import Decimal

import pytest
from redis.exceptions import RedisError

from app.config.config import RedisConfig
from app.constants import PIONEER, REPEATER, REDIS_KEY
from tests.unit.helpers import _make_redis_client


pytestmark = pytest.mark.asyncio


class TestGetProducts:
    """Корректная работа метода get_products."""

    async def test_get_products_parses_cache(
        self,
        redis_config: RedisConfig,
        credit_product_factory,
    ) -> None:
        """Возвращает продукты из кэша."""
        client, inner = _make_redis_client(redis_config)
        product = credit_product_factory()
        raw_product = json.dumps([product.model_dump(mode="json")])
        inner.get.return_value = raw_product

        product_list = await client.get_products(PIONEER)

        assert product_list is not None
        assert [product.name for product in product_list] == ["MicroLoan"]
        assert isinstance(product_list[0].interest_rate_daily, Decimal)

    async def test_get_products_returns_none_on_empty(
        self,
        redis_config: RedisConfig,
    ) -> None:
        """Если кэш пустой, возвращается None."""
        client, inner = _make_redis_client(redis_config)
        inner.get.return_value = None

        assert await client.get_products(PIONEER) is None
        inner.get.assert_awaited_once_with(f"{REDIS_KEY}:{PIONEER}")

    async def test_get_products_returns_none_on_redis_error(
        self,
        redis_config: RedisConfig,
    ) -> None:
        """Возвращает None (при ошибках)."""
        client, inner = _make_redis_client(redis_config)
        inner.get.side_effect = RedisError("RedisError")

        assert await client.get_products(PIONEER) is None

    async def test_get_products_returns_none_on_invalid_json(
        self,
        redis_config: RedisConfig,
    ) -> None:
        """Возвращает None (при невалидном JSON в кэше)."""
        client, inner = _make_redis_client(redis_config)
        inner.get.return_value = "not a json"

        assert await client.get_products(PIONEER) is None


class TestSetProducts:
    """Корректная работа метода set_products."""

    async def test_set_products(
        self,
        redis_config: RedisConfig,
        credit_product_factory,
    ) -> None:
        """Корректная работа метода set_products."""
        client, inner = _make_redis_client(redis_config)
        product = credit_product_factory()

        await client.set_products(REPEATER, [product])
        args, kwargs = inner.set.call_args
        parsed = json.loads(args[1])
        inner.set.assert_awaited_once()

        assert args[0] == f"{REDIS_KEY}:{REPEATER}"
        assert parsed[0]["name"] == "MicroLoan"
        assert kwargs["ex"] == redis_config.ttl

    async def test_set_products_redis_error(
        self,
        redis_config: RedisConfig,
        credit_product_factory,
    ) -> None:
        """RedisError при set_products."""
        client, inner = _make_redis_client(redis_config)
        inner.set.side_effect = RedisError("RedisError")

        await client.set_products(REPEATER, [credit_product_factory()])


async def test_close_redis_error(redis_config: RedisConfig) -> None:
    """RedisError при close логируется."""
    client, inner = _make_redis_client(redis_config)
    inner.aclose.side_effect = RedisError("RedisError")

    await client.close()

    inner.aclose.assert_awaited_once()
