from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.constants import PHONE_PATTERN, EventType
from app.schemas.credit_client import DataServiceProfile
from app.schemas.credit_history import CreditHistory


class KafkaMessage(BaseModel):
    """Сообщение в Kafka."""

    version: int
    occurred_at: datetime
    phone: str = Field(
        ...,
        pattern=PHONE_PATTERN,
        description="11 цифр, начинается с 7.",
    )
    event: EventType
    profile: DataServiceProfile | None = None
    history_entry: CreditHistory

    model_config = ConfigDict(extra="forbid")
