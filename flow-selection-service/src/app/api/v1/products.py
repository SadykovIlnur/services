from fastapi import APIRouter

from app.constants import PIONEER, REPEATER
from app.dependencies import DataServiceClientDep, RedisClientDep
from app.schemas.phone import PhoneRequest
from app.schemas.product import ProductResponse


router = APIRouter(prefix="/products", tags=["Products"])


@router.post("", response_model=ProductResponse)
async def post_products(
    phone_number: PhoneRequest,
    data_service_client: DataServiceClientDep,
    redis_client: RedisClientDep,
) -> ProductResponse:
    """
    Определяет тип клиента по номеру телефона
    (через запрос в сервис data-service) и
    возвращает список доступных кредитных продуктов.
    Продукты ищутся в кэше Redis; если там нет - запрашиваются в data-service и
    помещаются в кэш.
    """
    current_number = phone_number.phone
    is_repeater = await data_service_client.user_existance(current_number)
    flow_type = REPEATER if is_repeater else PIONEER
    available_products = await redis_client.get_products(flow_type)
    if available_products is None:
        available_products = await data_service_client.get_products(flow_type)
        await redis_client.set_products(flow_type, available_products)
    return ProductResponse(
        flow_type=flow_type, available_products=available_products
    )
