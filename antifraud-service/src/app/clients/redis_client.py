import asyncio
import logging
import time
from uuid import uuid4

from redis.asyncio import ConnectionPool, Redis
from redis.exceptions import RedisError

from app.config.config import RedisConfig
from app.constants import ATTEMPTS_WINDOW
from app.exceptions.redis_exceptions import RedisClientError


logger = logging.getLogger(__name__)


class RedisClient:
    """Кэш хранения данных о заявках в Redis."""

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
        self._retries = config.retries

    def get_key(self, phone: str) -> str:
        """Полный ключ Redis."""
        return f"{self._key_prefix}:{phone}"

    async def close(self) -> None:
        """Закрывает соединение с Redis."""
        try:
            await self._client.aclose()
        except RedisError as exception:
            logger.warning("Closing Redis client error: %r", exception)

    async def _set_attempt_process(
        self,
        *,
        key: str,
        attempt_id: str,
        now: float,
        window_start: float,
    ) -> int:
        """
        Выполняет в одной транзакции: очистку устаревших заявок,
        добавление новой заявки, установку TTL, подсчёт текущего кол-ва заявок.
        """
        pipe = self._client.pipeline(transaction=True)
        pipe.zremrangebyscore(key, 0, window_start)
        pipe.zadd(key, {attempt_id: now})
        pipe.expire(key, self._ttl)
        pipe.zcard(key)
        redis_pipeline = await pipe.execute()
        return int(redis_pipeline[-1])

    async def set_attempt(self, phone: str) -> int:
        """
        Сохраняет заявку в кэш;
        возвращает кол-во выполненных заявок за ATTEMPTS_WINDOW время.
        Ретраит запрос при таймаутах, сетевых ошибках.
        При недоступности Redis - RedisClientError.
        """
        key = self.get_key(phone)
        max_attempts = self._retries.max_attempts
        delay = self._retries.delay
        last_error = None
        attempt_id = str(uuid4())

        for attempt in range(1, max_attempts + 1):
            now = time.time()
            window_start = now - ATTEMPTS_WINDOW
            is_last = attempt == max_attempts
            try:
                attempts_count = await self._set_attempt_process(
                    key=key,
                    attempt_id=attempt_id,
                    now=now,
                    window_start=window_start,
                )
            except (TimeoutError, RedisError) as exception:
                last_error = exception
                self._log_attempt(
                    logging.WARNING,
                    "Redis pipeline failed",
                    key,
                    attempt,
                    max_attempts,
                    exception,
                )
            else:
                return attempts_count

            if not is_last:
                await asyncio.sleep(delay)

        self._log_attempt(
            logging.ERROR,
            "Redis is unavailable",
            key,
            max_attempts,
            max_attempts,
            last_error,
        )
        raise RedisClientError("Redis is unavailable") from last_error

    @staticmethod
    def _log_attempt(
        level: int,
        message: str,
        key: str,
        attempt: int,
        max_attempts: int,
        error: object,
    ) -> None:
        logger.log(
            level,
            "%s: key=%s attempt=%d/%d error=%s",
            message,
            key,
            attempt,
            max_attempts,
            error,
        )
