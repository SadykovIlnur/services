from pydantic import BaseModel, ConfigDict

from app.constants import DecisionType
from app.schemas.credit_client import UserData
from app.schemas.product import CreditProduct


class PioneerScoringRequest(BaseModel):
    user_data: UserData
    products: list[CreditProduct]

    model_config = ConfigDict(extra="forbid")


class RepeaterScoringRequest(PioneerScoringRequest):
    pass


class ScoringResponse(BaseModel):
    decision: DecisionType
    product: CreditProduct | None

    model_config = ConfigDict(from_attributes=True)
