from pydantic import BaseModel, ConfigDict, Field

from app.constants import (
    PHONE_PATTERN,
    SCHEMAS_MAX_AGE,
    SCHEMAS_MIN_AGE,
    SCHEMAS_MIN_MONTHLY_INCOME,
    EmploymentType,
)


class DataServiceProfile(BaseModel):
    """Профиль клиента из data-service."""

    age: int = Field(
        ...,
        ge=SCHEMAS_MIN_AGE,
        le=SCHEMAS_MAX_AGE,
        description="Возраст клиента в годах (0–120).",
    )
    monthly_income: int = Field(
        ...,
        ge=SCHEMAS_MIN_MONTHLY_INCOME,
        description="Сумма в копейках, не может быть отрицательной.",
    )
    employment_type: EmploymentType
    has_property: bool

    model_config = ConfigDict(extra="forbid")


class UserData(DataServiceProfile):
    """Данные клиента из запроса."""

    phone: str = Field(
        ...,
        pattern=PHONE_PATTERN,
        description="11 цифр, начинается с 7.",
    )
