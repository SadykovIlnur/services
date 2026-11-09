from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import TIMESTAMP, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.constants import LOAN_ID_LENGTH, PHONE_LENGTH
from app.models.base import Base


if TYPE_CHECKING:
    from app.models.loan_status import LoanStatus
    from app.models.product import Product
    from app.models.profile import Profile


class Loan(Base):
    """Модель записи займа."""

    __tablename__ = "loans"

    loan_id: Mapped[str] = mapped_column(
        String(LOAN_ID_LENGTH), primary_key=True
    )
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    issue_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False
    )
    term_days: Mapped[int] = mapped_column(Integer, nullable=False)
    status_id: Mapped[int] = mapped_column(
        ForeignKey("loan_statuses.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    close_date: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True), nullable=True
    )
    phone: Mapped[str] = mapped_column(
        String(PHONE_LENGTH),
        ForeignKey("profiles.phone", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    product: Mapped["Product"] = relationship(
        back_populates="loans",
        lazy="joined",
    )
    status: Mapped["LoanStatus"] = relationship(
        back_populates="loans",
        lazy="joined",
    )
    profile: Mapped["Profile"] = relationship(back_populates="loans")

    @property
    def product_name(self) -> str:
        return self.product.name

    @property
    def status_name(self) -> str:
        return self.status.name

    def __repr__(self) -> str:
        return f"Loan(loan_id={self.loan_id})"
