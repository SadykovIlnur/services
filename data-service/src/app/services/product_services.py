from sqlalchemy import select

from app.constants import FlowType
from app.db.session import db_dependency
from app.models.product import Product
from app.schemas.product import ProductResponse
from app.services.mappers import product_model_to_schema


async def get_products(
    flow_type: FlowType | None = None,
) -> list[ProductResponse]:
    """
    Возвращает список кредитных продуктов.
    При необходимости фильтрует по flow_type.
    """
    async with db_dependency.session_factory() as session:
        query = select(Product).order_by(Product.id)
        if flow_type is not None:
            query = query.where(Product.flow_type == flow_type)
        products = await session.scalars(query)
        return [product_model_to_schema(product) for product in products]
