from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.constants import PHONE_LENGTH
from app.models.base import Base


if TYPE_CHECKING:
    from app.models.employment_type import EmploymentType
    from app.models.loan import Loan


class Profile(Base):
    """Модель профиля клиента."""

    __tablename__ = "profiles"

    phone: Mapped[str] = mapped_column(String(PHONE_LENGTH), primary_key=True)
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    monthly_income: Mapped[int] = mapped_column(Integer, nullable=False)
    employment_type_id: Mapped[int] = mapped_column(
        ForeignKey("employment_types.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    has_property: Mapped[bool] = mapped_column(Boolean, nullable=False)

    employment_type: Mapped["EmploymentType"] = relationship(
        back_populates="profiles",
    )
    loans: Mapped[list["Loan"]] = relationship(
        back_populates="profile",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    @property
    def employment_type_name(self) -> str:
        return self.employment_type.name

    def __repr__(self) -> str:
        return f"Profile(phone={self.phone})"
