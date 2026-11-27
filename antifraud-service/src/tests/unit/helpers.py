from app.clients.redis_client import RedisClient
from app.config.config import RedisConfig, RetriesConfig
from app.constants import ATTEMPTS_WINDOW


def redis_config(max_attempts: int = 2) -> RedisConfig:
    """Конфиг интеграции с Redis."""
    return RedisConfig(
        url="redis://localhost:6379/0",
        ttl=ATTEMPTS_WINDOW,
        timeout=1.0,
        retries=RetriesConfig(max_attempts=max_attempts, delay=0.0),
    )


def make_redis_client() -> RedisClient:
    """Создаёт RedisClient с тестовой конфигурацией."""
    config = redis_config()
    return RedisClient(config)
