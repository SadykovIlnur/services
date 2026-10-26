from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.constants import PHONE_PATTERN
from app.schemas.loan_history import LoanHistory, LoanRequestData
from app.schemas.profile import Profile


class UserDataRequest(BaseModel):
    phone: str = Field(
        ...,
        pattern=PHONE_PATTERN,
        description="11 цифр, начинается с 7.",
    )
    profile: Profile | None = None
    loan_entry: LoanRequestData | None = None

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def validate_empty_request(self) -> Self:
        if self.profile is None and self.loan_entry is None:
            raise ValueError(
                "Необходимо передать одно из полей: profile или loan_entry."
            )
        return self


class UserDataResponse(BaseModel):
    phone: str = Field(
        ...,
        pattern=PHONE_PATTERN,
        description="11 цифр, начинается с 7.",
    )
    profile: Profile
    history: list[LoanHistory]

    model_config = ConfigDict(extra="forbid")
