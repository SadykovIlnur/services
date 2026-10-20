import asyncio

from fastapi import APIRouter

from app.constants import CREDIT_PRODUCTS, PIONEER, REPEATER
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
            available_products = []
        else:
            _phones_base.add(current_number)
            flow_type = PIONEER
            available_products = list(CREDIT_PRODUCTS)
    return ProductResponse(
        flow_type=flow_type, available_products=available_products
    )
