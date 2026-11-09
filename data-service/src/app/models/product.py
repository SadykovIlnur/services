from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.constants import FLOW_TYPE_LENGTH, PRODUCT_NAME_LENGTH
from app.models.base import Base


if TYPE_CHECKING:
    from app.models.loan import Loan


class Product(Base):
    """Модель кредитного продукта."""

    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(
        String(PRODUCT_NAME_LENGTH),
        unique=True,
        nullable=False,
        index=True,
    )
    max_amount: Mapped[int] = mapped_column(Integer, nullable=False)
    term_days: Mapped[int] = mapped_column(Integer, nullable=False)
    interest_rate_daily: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False
    )
    flow_type: Mapped[str] = mapped_column(
        String(FLOW_TYPE_LENGTH), nullable=False, index=True
    )

    loans: Mapped[list["Loan"]] = relationship(back_populates="product")

    def __repr__(self) -> str:
        return f"Product(id={self.id}, name={self.name})"
