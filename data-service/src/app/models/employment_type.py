from typing import TYPE_CHECKING

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.constants import EMPLOYMENT_TYPE_LENGTH
from app.models.base import Base


if TYPE_CHECKING:
    from app.models.profile import Profile


class EmploymentType(Base):
    """Модель типа занятости."""

    __tablename__ = "employment_types"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(
        String(EMPLOYMENT_TYPE_LENGTH),
        unique=True,
        nullable=False,
        index=True,
    )

    profiles: Mapped[list["Profile"]] = relationship(
        back_populates="employment_type",
    )

    def __repr__(self) -> str:
        return f"EmploymentType(id={self.id}, name={self.name})"
