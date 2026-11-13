import json
import logging

from redis.asyncio import ConnectionPool, Redis
from redis.exceptions import RedisError

from app.config.config import RedisConfig
from app.constants import FlowType
from app.schemas.product import CreditProduct


logger = logging.getLogger(__name__)


class RedisClient:
    """
    Кэш кредитных продуктов в Redis.
    При недоступности Redis исключения только логируются
    (``get`` возвращает ``None``).
    """

    def __init__(self, config: RedisConfig) -> None:
        pool = ConnectionPool.from_url(
            config.url,
            decode_responses=True,
            socket_timeout=config.timeout,
            socket_connect_timeout=config.timeout,
        )
        self._client = Redis.from_pool(pool)
        self._ttl = config.ttl
        self._key_prefix = config.key_prefix

    def _key(self, flow_type: FlowType) -> str:
        return f"{self._key_prefix}:{flow_type}"

    async def close(self) -> None:
        """Закрывает соединение с Redis."""
        try:
            await self._client.aclose()
        except RedisError as exception:
            logger.warning("Closing Redis client error: %r", exception)

    async def get_products(
        self, flow_type: FlowType
    ) -> list[CreditProduct] | None:
        """Возвращает продукты из кэша или None (при ошибках)."""
        key = self._key(flow_type)
        try:
            raw_products = await self._client.get(key)
        except RedisError as exception:
            logger.warning("Redis GET failed: key=%s error=%r", key, exception)
            return None

        if raw_products is None:
            return None

        try:
            product_list = json.loads(raw_products)
            return [
                CreditProduct.model_validate(product)
                for product in product_list
            ]
        except (TypeError, ValueError) as exception:
            logger.warning(
                "Invalid products from cache: key=%s error=%r", key, exception
            )
            return None

    async def set_products(
        self, flow_type: FlowType, product_list: list[CreditProduct]
    ) -> None:
        """Сохраняет продукты в кэш."""
        key = self._key(flow_type)
        product_json = json.dumps(
            [product.model_dump(mode="json") for product in product_list]
        )
        try:
            await self._client.set(key, product_json, ex=self._ttl)
        except RedisError as exception:
            logger.warning("Redis SET failed: key=%s error=%r", key, exception)
