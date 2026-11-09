from datetime import date
from typing import Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    model_validator,
)

from app.constants import (
    ALL_CREATE_FIELDS,
    CLOSED,
    CREATE_SIGNAL_FIELDS,
    LOAN_ID_PATTERN,
    MIN_LENGTH_PRODUCT_NAME,
    OPEN,
    CreditStatus,
)


def validate_open_close_date(
    status: CreditStatus | None, close_date: date | None
) -> None:
    """close_date допустим только при status != 'open'."""
    if status == OPEN and close_date is not None:
        raise ValueError("Если status = open, close_date должен быть null.")


class LoanBase(BaseModel):
    """Общая базовая модель записи займа."""

    loan_id: str = Field(
        ...,
        pattern=LOAN_ID_PATTERN,
        description="Уникальный id займа типа 'loan_{phone}_{timestamp}'.",
    )
    close_date: date | None = None


class LoanHistory(LoanBase):
    """Полная запись займа: хранится в storage, отдаётся в ответе."""

    product_name: str = Field(..., min_length=MIN_LENGTH_PRODUCT_NAME)
    amount: int = Field(..., ge=0, description="Сумма займа в копейках.")
    issue_date: date = Field(..., description="Дата выдачи.")
    term_days: int = Field(..., ge=0, description="Срок выдачи (в днях).")
    status: CreditStatus

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def validate_close_date(self) -> Self:
        """close_date может быть null только если status = open."""
        validate_open_close_date(self.status, self.close_date)
        if self.status == CLOSED:
            if self.close_date is None:
                raise ValueError(
                    "close_date может быть null только если status = open"
                )
            if self.close_date < self.issue_date:
                raise ValueError("close_date не может быть меньше issue_date.")
        return self


class LoanRequestData(LoanBase):
    """Тело PUT-запроса записи займа. Часть полей может быть None."""

    product_name: str | None = Field(
        default=None, min_length=MIN_LENGTH_PRODUCT_NAME
    )
    amount: int | None = Field(
        default=None,
        ge=0,
        description="Сумма займа в копейках.",
    )
    issue_date: date | None = Field(default=None, description="Дата выдачи.")
    term_days: int | None = Field(
        default=None, ge=0, description="Срок выдачи (в днях)."
    )
    status: CreditStatus | None = None

    @model_validator(mode="after")
    def validate_consistency(self) -> Self:
        """
        Отсекает невалидный запрос до вызова методов, меняяющих хранилище.
        """
        create_signal = [
            field
            for field in CREATE_SIGNAL_FIELDS
            if getattr(self, field) is not None
        ]

        if not create_signal:
            validate_open_close_date(self.status, self.close_date)
            return self

        missing_fields = [
            field
            for field in ALL_CREATE_FIELDS
            if getattr(self, field) is None
        ]
        if missing_fields:
            raise ValueError(
                f"Не хватает обязательных полей: {missing_fields}"
            )

        try:
            LoanHistory.model_validate(self.model_dump())
        except ValidationError as exception:
            raise ValueError(str(exception)) from exception
        return self
