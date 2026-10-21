from datetime import date

from pydantic import BaseModel, ConfigDict, Field

from app.constants import CreditStatus


class CreditHistory(BaseModel):
    """Кредитная история (единичная запись)."""

    product_name: str
    amount: int = Field(..., ge=0, description="Сумма займа в копейках.")
    issue_date: date = Field(..., description="Дата выдачи.")
    term_days: int = Field(..., ge=0, description="Срок выдачи (в днях).")
    status: CreditStatus
    close_date: date | None = None

    model_config = ConfigDict(extra="forbid")
