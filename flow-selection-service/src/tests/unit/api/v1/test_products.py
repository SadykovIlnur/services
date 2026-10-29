from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException, status

from app.api.v1.products import post_products
from app.clients.data_service import DataServiceClient
from app.constants import (
    PIONEER_CREDIT_PRODUCTS,
    PIONEER,
    REPEATER,
    REPEATER_CREDIT_PRODUCTS,
)
from app.schemas.phone import PhoneRequest
from tests.constants import TEST_PHONE


pytestmark = pytest.mark.asyncio


def _make_client(returns: bool) -> AsyncMock:
    """Мок DataServiceClient с заданным ответом user_existance."""
    client = AsyncMock(spec=DataServiceClient)
    client.user_existance.return_value = returns
    return client


async def test_new_phone_returns_pioneer() -> None:
    """Получение списка кредитных продуктов новым клиентом."""
    data_service_client = _make_client(returns=False)

    response = await post_products(
        PhoneRequest(phone=TEST_PHONE),
        data_service_client
    )

    assert response.flow_type == PIONEER
    assert response.available_products == PIONEER_CREDIT_PRODUCTS
    data_service_client.user_existance.assert_awaited_once_with(TEST_PHONE)


async def test_same_phone_returns_repeater() -> None:
    """Получение списка кредитных продуктов повторно."""
    data_service_client = _make_client(returns=True)

    response = await post_products(
        PhoneRequest(phone=TEST_PHONE),
        data_service_client
    )

    assert response.flow_type == REPEATER
    assert response.available_products == REPEATER_CREDIT_PRODUCTS
    data_service_client.user_existance.assert_awaited_once_with(TEST_PHONE)


async def test_data_service_error() -> None:
    """502 от data-service пробрасывается наружу."""
    data_service_client = AsyncMock(spec=DataServiceClient)
    data_service_client.user_existance.side_effect = HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail="data-service is unavailable",
    )

    with pytest.raises(HTTPException) as exc_info:
        await post_products(
            PhoneRequest(phone=TEST_PHONE), data_service_client
        )
    assert exc_info.value.status_code == status.HTTP_502_BAD_GATEWAY
