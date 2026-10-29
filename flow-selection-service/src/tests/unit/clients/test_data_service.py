import httpx
import pytest
from fastapi import HTTPException, status

from app.config.config import DataServiceConfig
from tests.constants import TEST_PHONE
from tests.unit.clients.helpers import make_client


pytestmark = pytest.mark.asyncio


async def test_user_existance_returns_true(config: DataServiceConfig) -> None:
    """Возвращает True при ответе 200. """
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code=status.HTTP_200_OK, json={})

    async with make_client(config, handler) as client:
        assert await client.user_existance(TEST_PHONE) is True


async def test_user_existance_returns_false(config: DataServiceConfig) -> None:
    """Возвращает False при ответе 404. """
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code=status.HTTP_404_NOT_FOUND, json={})

    async with make_client(config, handler) as client:
        assert await client.user_existance(TEST_PHONE) is False


async def test_retries_and_raises_502(config: DataServiceConfig) -> None:
    """Возвращает ошибку 502 после ретраев. """
    attempts: list[int] = []

    def handler(_request: httpx.Request) -> httpx.Response:
        attempts.append(1)
        return httpx.Response(status_code=status.HTTP_503_SERVICE_UNAVAILABLE)

    async with make_client(config, handler) as client:
        with pytest.raises(HTTPException) as exc_info:
            await client.user_existance(TEST_PHONE)

    assert exc_info.value.status_code == status.HTTP_502_BAD_GATEWAY
    assert len(attempts) == config.retries.max_attempts


async def test_retries_on_timeout_and_raises_502(
    config: DataServiceConfig
) -> None:
    """Возвращает ошибку 502 после таймаута. """
    attempts: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        attempts.append(1)
        raise httpx.TimeoutException("timeout", request=request)

    async with make_client(config, handler) as client:
        with pytest.raises(HTTPException) as exc_info:
            await client.user_existance(TEST_PHONE)

    assert exc_info.value.status_code == status.HTTP_502_BAD_GATEWAY
    assert len(attempts) == config.retries.max_attempts


async def test_no_retry_on_4xx(config: DataServiceConfig) -> None:
    """4xx не ретраится, ошибка 502."""
    attempts: list[int] = []

    def handler(_request: httpx.Request) -> httpx.Response:
        attempts.append(1)
        return httpx.Response(
            status_code=status.HTTP_400_BAD_REQUEST, json={}
        )

    async with make_client(config, handler) as client:
        with pytest.raises(HTTPException) as exc_info:
            await client.user_existance(TEST_PHONE)

    assert exc_info.value.status_code == status.HTTP_502_BAD_GATEWAY
    assert len(attempts) == 1
