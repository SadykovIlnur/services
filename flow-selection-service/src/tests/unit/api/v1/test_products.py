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
from tests.unit.helpers import (
    _make_client,
    _make_redis,
    _products_converter
)


pytestmark = pytest.mark.asyncio


async def test_new_phone_returns_pioneer() -> None:
    """Получение списка кредитных продуктов новым клиентом (+кэширование)."""
    data_service_client = _make_client(is_repeater=False)
    expected_products = _products_converter(PIONEER_CREDIT_PRODUCTS)
    data_service_client.get_products.return_value = expected_products
    redis_client = _make_redis(product_list=None)

    response = await post_products(
        PhoneRequest(phone=TEST_PHONE),
        data_service_client,
        redis_client,
    )

    assert response.flow_type == PIONEER
    assert response.available_products == expected_products
    data_service_client.user_existance.assert_awaited_once_with(TEST_PHONE)
    redis_client.get_products.assert_awaited_once_with(PIONEER)
    data_service_client.get_products.assert_awaited_once_with(PIONEER)
    redis_client.set_products.assert_awaited_once()


async def test_same_phone_returns_repeater() -> None:
    """Получение списка кредитных продуктов повторно (+кэширование)."""
    data_service_client = _make_client(is_repeater=True)
    expected_products = _products_converter(REPEATER_CREDIT_PRODUCTS)
    data_service_client.get_products.return_value = expected_products
    redis_client = _make_redis(product_list=None)

    response = await post_products(
        PhoneRequest(phone=TEST_PHONE),
        data_service_client,
        redis_client,
    )

    assert response.flow_type == REPEATER
    assert response.available_products == expected_products
    redis_client.get_products.assert_awaited_once_with(REPEATER)
    data_service_client.get_products.assert_awaited_once_with(REPEATER)


async def test_cache_skips_data_service_products() -> None:
    """При наличии кеша data_service.get_products не вызывается."""
    cached_products = _products_converter(PIONEER_CREDIT_PRODUCTS)
    data_service_client = _make_client(is_repeater=False)
    redis_client = _make_redis(product_list=cached_products)
    response = await post_products(
        PhoneRequest(phone=TEST_PHONE),
        data_service_client,
        redis_client,
    )
    assert response.flow_type == PIONEER
    assert response.available_products == cached_products
    data_service_client.get_products.assert_not_awaited()
    redis_client.set_products.assert_not_awaited()


async def test_data_service_user_existance_error() -> None:
    """502 от user_existance пробрасывается наружу."""
    data_service_client = AsyncMock(spec=DataServiceClient)
    data_service_client.user_existance.side_effect = HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail="data-service is unavailable",
    )
    redis_client = _make_redis(product_list=None)

    with pytest.raises(HTTPException) as exception:
        await post_products(
            PhoneRequest(phone=TEST_PHONE), data_service_client, redis_client
        )

    assert exception.value.status_code == status.HTTP_502_BAD_GATEWAY
    redis_client.get_products.assert_not_awaited()
    redis_client.set_products.assert_not_awaited()


async def test_data_service_get_products_error() -> None:
    """502 от get_products пробрасывается наружу."""
    data_service_client = _make_client(is_repeater=False)
    data_service_client.get_products.side_effect = HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail="data-service is unavailable",
    )
    redis_client = _make_redis(product_list=None)

    with pytest.raises(HTTPException) as exception:
        await post_products(
            PhoneRequest(phone=TEST_PHONE),
            data_service_client,
            redis_client,
        )

    assert exception.value.status_code == status.HTTP_502_BAD_GATEWAY
    redis_client.set_products.assert_not_awaited()
