import asyncio

from fastapi import APIRouter

from app.constants import (
    PIONEER,
    PIONEER_CREDIT_PRODUCTS,
    REPEATER,
    REPEATER_CREDIT_PRODUCTS,
)
from app.schemas.phone import PhoneRequest
from app.schemas.product import ProductResponse


router = APIRouter(prefix="/products", tags=["Products"])
_phones_base: set[str] = set()
_phones_lock = asyncio.Lock()


@router.post("", response_model=ProductResponse)
async def post_products(phone_number: PhoneRequest) -> ProductResponse:
    """
    Определяет тип клиента по номеру телефона и
    возвращает список доступных кредитных продуктов.
    """
    current_number = phone_number.phone
    async with _phones_lock:
        if current_number in _phones_base:
            flow_type = REPEATER
            available_products = list(REPEATER_CREDIT_PRODUCTS)
        else:
            _phones_base.add(current_number)
            flow_type = PIONEER
            available_products = list(PIONEER_CREDIT_PRODUCTS)
    return ProductResponse(
        flow_type=flow_type, available_products=available_products
    )
