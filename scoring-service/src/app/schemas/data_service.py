from pydantic import BaseModel, ConfigDict, Field

from app.constants import PHONE_PATTERN
from app.schemas.credit_client import DataServiceProfile
from app.schemas.credit_history import CreditHistory


class UserDataRequest(BaseModel):
    """Тело PUT-запроса к data-service."""

    phone: str = Field(
        ...,
        pattern=PHONE_PATTERN,
        description="11 цифр, начинается с 7.",
    )
    profile: DataServiceProfile | None = None
    loan_entry: CreditHistory | None = None

    model_config = ConfigDict(extra="forbid")


class UserDataResponse(BaseModel):
    """Ответ GET-запроса от data-service."""

    phone: str = Field(
        ...,
        pattern=PHONE_PATTERN,
        description="11 цифр, начинается с 7.",
    )
    profile: DataServiceProfile
    history: list[CreditHistory]

    model_config = ConfigDict(extra="forbid")
