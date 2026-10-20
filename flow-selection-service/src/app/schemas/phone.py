from pydantic import BaseModel, Field

from app.constants import PHONE_PATTERN


class PhoneRequest(BaseModel):
    phone: str = Field(
        ...,
        pattern=PHONE_PATTERN,
        description="11 цифр, начинается с 7.",
    )

    model_config = {"from_attributes": True}
