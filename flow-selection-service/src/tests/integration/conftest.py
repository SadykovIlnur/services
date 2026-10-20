from collections.abc import AsyncIterator

import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.constants import TEST_URL
from app.service import app


@pytest_asyncio.fixture
async def client() -> AsyncIterator[AsyncClient]:
    """Создаёт HTTP-клиент для тестирования."""
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url=TEST_URL
    ) as async_client:
        yield async_client
