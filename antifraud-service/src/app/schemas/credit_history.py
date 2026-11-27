from datetime import date
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.constants import (
    CLOSED,
    LOAN_ID_PATTERN,
    OPEN,
    CreditStatus,
)


class CreditHistory(BaseModel):
    """Кредитная история (единичная запись)."""

    loan_id: str = Field(
        ...,
        pattern=LOAN_ID_PATTERN,
        description="Уникальный id займа типа 'loan_{phone}_{timestamp}'.",
    )
    product_name: str
    amount: int = Field(..., ge=0, description="Сумма займа в копейках.")
    issue_date: date = Field(..., description="Дата выдачи.")
    term_days: int = Field(..., ge=0, description="Срок выдачи (в днях).")
    status: CreditStatus
    close_date: date | None = None

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def validate_close_date(self) -> Self:
        """close_date может быть `null` только если `status = 'open'."""
        if self.status == OPEN and self.close_date is not None:
            raise ValueError(
                "Если `status = 'open', close_date должен быть `null`."
            )
        if self.status == CLOSED:
            if self.close_date is None:
                raise ValueError(
                    "close_date обязателен, если `status = 'closed'"
                )
            if self.close_date < self.issue_date:
                raise ValueError("close_date не может быть меньше issue_date.")
        return self
