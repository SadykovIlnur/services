from typing import TYPE_CHECKING

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.constants import PRODUCT_NAME_LENGTH
from app.models.base import Base


if TYPE_CHECKING:
    from app.models.loan import Loan


class Product(Base):
    """Модель названия кредитного продукта."""

    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(
        String(PRODUCT_NAME_LENGTH),
        unique=True,
        nullable=False,
        index=True,
    )

    loans: Mapped[list["Loan"]] = relationship(back_populates="product")

    def __repr__(self) -> str:
        return f"Product(id={self.id}, name={self.name})"
