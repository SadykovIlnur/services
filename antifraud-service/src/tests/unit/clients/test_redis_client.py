
from typing import Any

import pytest

from redis.exceptions import RedisError

from app.clients.redis_client import RedisClient
from app.constants import REDIS_KEY
from app.exceptions.redis_exceptions import RedisClientError
from tests.constants import PHONE
from tests.unit.helpers import make_redis_client


def test_key_format(redis_client: RedisClient) -> None:
    """Ключ Redis корректно формируется."""
    assert redis_client.get_key(PHONE) == f"{REDIS_KEY}:{PHONE}"


@pytest.mark.asyncio
async def test_set_attempt_returns_count(
    redis_client: RedisClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """set_attempt возвращает количество заявок из pipeline."""

    async def fake_process(**kwargs: Any) -> int:
        return 3

    monkeypatch.setattr(redis_client, "_set_attempt_process", fake_process)

    assert await redis_client.set_attempt(PHONE) == 3


@pytest.mark.asyncio
async def test_set_attempt_retries_on_redis_error(
    redis_client: RedisClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """При сбое Redis выполняется повторная попытка."""
    calls = 0

    async def flaky_process(**kwargs: Any) -> int:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise RedisError("temporary failure")
        return 2

    monkeypatch.setattr(redis_client, "_set_attempt_process", flaky_process)

    assert await redis_client.set_attempt(PHONE) == 2
    assert calls == 2


@pytest.mark.asyncio
async def test_set_attempt_retries_on_timeout_error(
    redis_client: RedisClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """TimeoutError на первой попытке, успех на второй."""
    calls = 0

    async def flaky_process(**kwargs: Any) -> int:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise TimeoutError("timeout")
        return 3

    monkeypatch.setattr(redis_client, "_set_attempt_process", flaky_process)

    assert await redis_client.set_attempt(PHONE) == 3
    assert calls == 2


@pytest.mark.asyncio
async def test_error_after_all_retries(
    redis_client: RedisClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """После исчерпания попыток вызывается RedisClientError."""

    async def always_fail(**kwargs: Any) -> int:
        raise TimeoutError("timeout")

    monkeypatch.setattr(redis_client, "_set_attempt_process", always_fail)

    with pytest.raises(RedisClientError):
        await redis_client.set_attempt(PHONE)


@pytest.mark.asyncio
async def test_close_suppresses_redis_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Ошибка при закрытии Redis не пробрасывается."""
    client = make_redis_client()

    async def failing_aclose() -> None:
        raise RedisError("close failed")

    monkeypatch.setattr(client._client, "aclose", failing_aclose)

    await client.close()


@pytest.mark.asyncio
async def test_close_success(monkeypatch: pytest.MonkeyPatch) -> None:
    """close() успешно закрывает клиент."""
    client = make_redis_client()
    closed = False

    async def success_aclose() -> None:
        nonlocal closed
        closed = True

    monkeypatch.setattr(client._client, "aclose", success_aclose)

    await client.close()

    assert closed is True
