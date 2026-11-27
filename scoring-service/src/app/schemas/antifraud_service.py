from pydantic import BaseModel, ConfigDict, Field

from app.constants import PHONE_PATTERN, AntifraudDecisionType
from app.schemas.credit_client import DataServiceProfile, UserData


class PioneerAntifraudRequest(BaseModel):
    """Запрос в антифрод-проверку (для pioneer)."""

    user_data: UserData

    model_config = ConfigDict(extra="forbid")


class RepeaterAntifraudRequest(BaseModel):
    """Запрос в антифрод-проверку (для repeater)."""

    phone: str = Field(
        ...,
        pattern=PHONE_PATTERN,
        description="11 цифр, начинается с 7.",
    )
    current_profile: DataServiceProfile

    model_config = ConfigDict(extra="forbid")


class AntifraudResponse(BaseModel):
    """Ответ антифрод-проверки."""

    decision: AntifraudDecisionType
    reasons: list[str]

    model_config = ConfigDict(from_attributes=True, extra="forbid")
