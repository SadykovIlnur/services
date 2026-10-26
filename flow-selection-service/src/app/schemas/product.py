from decimal import Decimal

from pydantic import BaseModel, Field

from app.constants import FlowType


class CreditProduct(BaseModel):
    """Кредитные продукты."""

    name: str
    max_amount: int = Field(..., ge=0, description="Цифра в копейках.")
    term_days: int = Field(..., ge=0)
    interest_rate_daily: Decimal

    model_config = {"from_attributes": True}


class ProductResponse(BaseModel):
    flow_type: FlowType
    available_products: list[CreditProduct]

    model_config = {"from_attributes": True}
