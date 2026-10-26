from pydantic import BaseModel, ConfigDict, Field

from app.constants import PHONE_PATTERN, DecisionType
from app.schemas.credit_client import UserData
from app.schemas.product import CreditProduct


class PioneerScoringRequest(BaseModel):
    user_data: UserData
    products: list[CreditProduct]

    model_config = ConfigDict(extra="forbid")


class RepeaterScoringRequest(BaseModel):
    phone: str = Field(
        ...,
        pattern=PHONE_PATTERN,
        description="11 цифр, начинается с 7.",
    )
    products: list[CreditProduct]

    model_config = ConfigDict(extra="forbid")


class ScoringResponse(BaseModel):
    decision: DecisionType
    product: CreditProduct | None

    model_config = ConfigDict(from_attributes=True)
