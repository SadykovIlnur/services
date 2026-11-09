from fastapi import APIRouter

from app.constants import FlowType
from app.schemas.product import ProductResponse
from app.services.product_services import get_products as product_list


router = APIRouter(prefix="/api", tags=["Products"])


@router.get("/products")
async def get_products(
    flow_type: FlowType | None = None,
) -> list[ProductResponse]:
    """Возвращает список кредитных продуктов."""
    return await product_list(flow_type)
