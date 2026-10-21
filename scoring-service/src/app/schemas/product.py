from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class CreditProduct(BaseModel):
    """Кредитные продукты."""

    name: str
    max_amount: int = Field(..., ge=0, description="Цифра в копейках.")
    term_days: int = Field(..., ge=0)
    interest_rate_daily: Decimal

    model_config = ConfigDict(from_attributes=True)
