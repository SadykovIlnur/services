import pytest

from app.api.v1.products import post_products
from app.constants import (
    PIONEER_CREDIT_PRODUCTS,
    PIONEER,
    REPEATER,
    REPEATER_CREDIT_PRODUCTS
)
from app.schemas.phone import PhoneRequest

pytestmark = pytest.mark.asyncio


async def test_new_phone_returns_pioneer() -> None:
    """Получение списка кредитных продуктов новым клиентом."""
    response = await post_products(PhoneRequest(phone="79123456789"))

    assert response.flow_type == PIONEER
    assert response.available_products == PIONEER_CREDIT_PRODUCTS


async def test_same_phone_returns_repeater() -> None:
    """Получение списка кредитных продуктов повторно."""
    phone = PhoneRequest(phone="79123456789")

    await post_products(phone)
    response = await post_products(phone)

    assert response.flow_type == REPEATER
    assert response.available_products == REPEATER_CREDIT_PRODUCTS


async def test_different_new_phones_return_pioneer() -> None:
    """Получение списка кредитных продуктов разными новыми клиентами."""
    first_response = await post_products(PhoneRequest(phone="79123456789"))
    second_response = await post_products(PhoneRequest(phone="79123456780"))

    assert first_response.flow_type == PIONEER
    assert second_response.flow_type == PIONEER
    assert first_response.available_products == PIONEER_CREDIT_PRODUCTS
    assert second_response.available_products == PIONEER_CREDIT_PRODUCTS
