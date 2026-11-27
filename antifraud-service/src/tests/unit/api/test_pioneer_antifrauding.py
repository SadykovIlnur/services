import httpx
import pytest
from fastapi import status

from app.constants import PASSED
from app.dependencies import get_redis_client
from app.service import app
from tests.constants import PIONEER_URL, TEST_BASE_URL
from tests.helpers import make_user_data
from tests.mocks import FakeRedisClient


@pytest.mark.asyncio
async def test_pioneer_endpoint_passed() -> None:
    """POST /pioneer/check -> HTTP_200_OK и decision=passed."""
    app.dependency_overrides[get_redis_client] = lambda: FakeRedisClient()
    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(
        transport=transport, base_url=TEST_BASE_URL
    ) as client:
        response = await client.post(
            PIONEER_URL,
            json={"user_data": make_user_data()},
        )

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {"decision": PASSED, "reasons": []}


@pytest.mark.asyncio
async def test_pioneer_endpoint_returns_502_on_redis_error() -> None:
    """POST /pioneer/check при сбое Redis -> HTTP_502_BAD_GATEWAY."""
    fake_redis = FakeRedisClient()
    fake_redis.fail_set = True
    app.dependency_overrides[get_redis_client] = lambda: fake_redis
    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(
        transport=transport, base_url=TEST_BASE_URL
    ) as client:
        response = await client.post(
            PIONEER_URL,
            json={"user_data": make_user_data()},
        )

    assert response.status_code == status.HTTP_502_BAD_GATEWAY
