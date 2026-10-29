from fastapi import APIRouter

from app.constants import (
    PIONEER,
    PIONEER_CREDIT_PRODUCTS,
    REPEATER,
    REPEATER_CREDIT_PRODUCTS,
)
from app.dependencies import DataServiceClientDep
from app.schemas.phone import PhoneRequest
from app.schemas.product import ProductResponse


router = APIRouter(prefix="/products", tags=["Products"])


@router.post("", response_model=ProductResponse)
async def post_products(
    phone_number: PhoneRequest, data_service_client: DataServiceClientDep
) -> ProductResponse:
    """
    Определяет тип клиента по номеру телефона
    (через запрос в сервис через data-service) и
    возвращает список доступных кредитных продуктов.
    """
    current_number = phone_number.phone
    is_repeater = await data_service_client.user_existance(current_number)

    if is_repeater:
        flow_type = REPEATER
        available_products = list(REPEATER_CREDIT_PRODUCTS)
    else:
        flow_type = PIONEER
        available_products = list(PIONEER_CREDIT_PRODUCTS)
    return ProductResponse(
        flow_type=flow_type, available_products=available_products
    )
