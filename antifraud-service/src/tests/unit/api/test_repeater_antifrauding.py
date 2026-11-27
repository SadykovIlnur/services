from fastapi import status
import httpx
import pytest

from app.constants import PASSED
from app.dependencies import get_data_service_client
from app.service import app
from tests.constants import PHONE, REPEATER_URL, TEST_BASE_URL
from tests.helpers import make_profile
from tests.mocks import DataServiceMock
from tests.unit.mocks import make_client, seed_user


@pytest.mark.asyncio
async def test_repeater_endpoint_passed() -> None:
    """POST /repeater/check -> HTTP_200_OK и decision=passed."""
    mock = DataServiceMock()
    seed_user(mock)
    data_service_client = make_client(mock)
    app.dependency_overrides[get_data_service_client] = (
        lambda: data_service_client
    )
    transport = httpx.ASGITransport(app=app)

    try:
        async with httpx.AsyncClient(
            transport=transport, base_url=TEST_BASE_URL
        ) as client:
            response = await client.post(
                REPEATER_URL,
                json={
                    "phone": PHONE,
                    "current_profile": make_profile(),
                },
            )
    finally:
        await data_service_client.close()

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {"decision": PASSED, "reasons": []}


@pytest.mark.asyncio
async def test_repeater_endpoint_returns_502_on_data_service_error() -> None:
    """POST /repeater/check при сбое data-service -> HTTP_502_BAD_GATEWAY."""
    mock = DataServiceMock()
    mock.fail_get(times=10)
    data_service_client = make_client(mock)
    app.dependency_overrides[get_data_service_client] = (
        lambda: data_service_client
    )
    transport = httpx.ASGITransport(app=app)

    try:
        async with httpx.AsyncClient(
            transport=transport, base_url=TEST_BASE_URL
        ) as client:
            response = await client.post(
                REPEATER_URL,
                json={
                    "phone": PHONE,
                    "current_profile": make_profile(),
                },
            )
    finally:
        await data_service_client.close()

    assert response.status_code == status.HTTP_502_BAD_GATEWAY
