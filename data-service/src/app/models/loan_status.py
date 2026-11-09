from typing import TYPE_CHECKING

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.constants import STATUS_LENGTH
from app.models.base import Base


if TYPE_CHECKING:
    from app.models.loan import Loan


class LoanStatus(Base):
    """Модель статуса займа."""

    __tablename__ = "loan_statuses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(
        String(STATUS_LENGTH),
        unique=True,
        nullable=False,
        index=True,
    )

    loans: Mapped[list["Loan"]] = relationship(back_populates="status")

    def __repr__(self) -> str:
        return f"LoanStatus(id={self.id}, name={self.name})"
