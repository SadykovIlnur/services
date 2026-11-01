from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.constants import PHONE_PATTERN, EventType
from app.schemas.loan_history import LoanHistory
from app.schemas.profile import Profile


class KafkaMessage(BaseModel):
    """Сообщение из Kafka."""

    version: int
    occurred_at: datetime
    phone: str = Field(
        ...,
        pattern=PHONE_PATTERN,
        description="11 цифр, начинается с 7.",
    )
    event: EventType
    profile: Profile | None = None
    history_entry: LoanHistory

    model_config = ConfigDict(extra="forbid")
