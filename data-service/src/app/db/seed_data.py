import asyncio
import csv
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
import re

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import db_dependency
from app.models import (
    EmploymentType,
    Loan,
    LoanStatus,
    Product,
    Profile,
)


DATA_DIR = Path(__file__).resolve().parents[1] / "data"

_RELATIVE_DATE_RE = re.compile(r"^today(?P<sign>[+-])(?P<days>\d+)d$")

_SEEDED_MODELS = (
    EmploymentType,
    LoanStatus,
    Product,
    Profile,
    Loan,
)


def _read_csv(filename: str) -> list[dict[str, str]]:
    """Читает CSV-файл из app/data."""
    path = DATA_DIR / filename
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def _parse_bool(value: str) -> bool:
    """Преобразует строку в bool."""
    normalized_value = value.strip().lower()
    if normalized_value in {"true", "1", "yes", "y"}:
        return True
    if normalized_value in {"false", "0", "no", "n"}:
        return False
    raise ValueError(f"Некорректное значение bool: {value!r}")


def _parse_datetime(value: str) -> datetime | None:
    """
    Преобразует дату:
    - пусто    в None
    - today    в сегодня (UTC)
    - today-Nd в сегодня минус N дней
    - today+Nd в сегодня плюс N дней
    - ISO-дата в абсолютная (fallback), naive трактуется как UTC
    """
    now = datetime.now(tz=UTC)
    value = value.strip()
    if not value:
        return None
    if value == "today":
        return now

    match = _RELATIVE_DATE_RE.match(value)
    if match:
        sign = 1 if match["sign"] == "+" else -1
        days = int(match["days"])
        return now + timedelta(days=sign * days)

    date_time = datetime.fromisoformat(value)
    if date_time.tzinfo is None:
        date_time = date_time.replace(tzinfo=UTC)
    return date_time


def _parse_required_datetime(value: str) -> datetime:
    """Преобразует обязательную дату."""
    date_time = _parse_datetime(value)
    if date_time is None:
        raise ValueError("Обязательное поле даты пустое")
    return date_time


async def _empty_db_check(session: AsyncSession) -> bool:
    """Проверяет, что заполняемые таблицы пусты."""
    for model in _SEEDED_MODELS:
        has_data = await session.scalar(select(model).limit(1))
        if has_data is not None:
            return False
    return True


async def _seed_base(
    session: AsyncSession,
    filename: str,
    model: type[EmploymentType | LoanStatus],
) -> None:
    for row in _read_csv(filename):
        await session.merge(
            model(
                id=int(row["id"]),
                name=row["name"],
            )
        )


async def _seed_products(session: AsyncSession) -> None:
    """Заполняет таблицу products."""
    for row in _read_csv("product.csv"):
        await session.merge(
            Product(
                id=int(row["id"]),
                name=row["name"],
                max_amount=int(row["max_amount"]),
                term_days=int(row["term_days"]),
                interest_rate_daily=Decimal(row["interest_rate_daily"]),
                flow_type=row["flow_type"],
            )
        )


async def _seed_profiles(session: AsyncSession) -> None:
    """Заполняет таблицу profile."""
    for row in _read_csv("profile.csv"):
        await session.merge(
            Profile(
                phone=row["phone"],
                age=int(row["age"]),
                monthly_income=int(row["monthly_income"]),
                employment_type_id=int(row["employment_type_id"]),
                has_property=_parse_bool(row["has_property"]),
            )
        )


async def _seed_loans(session: AsyncSession) -> None:
    """Заполняет таблицу loan."""
    for row in _read_csv("loan.csv"):
        await session.merge(
            Loan(
                loan_id=row["loan_id"],
                product_id=int(row["product_id"]),
                amount=int(row["amount"]),
                issue_date=_parse_required_datetime(row["issue_date"]),
                term_days=int(row["term_days"]),
                status_id=int(row["status_id"]),
                close_date=_parse_datetime(row["close_date"]),
                phone=row["phone"],
            )
        )


async def seed_data() -> None:
    """
    Заполняет таблицы БД данными из CSV-файлов.
    Порядок не нарушать:
    employment_types - loan_statuses - products - profiles - loans.
    """
    async with db_dependency.session_factory() as session:
        if not await _empty_db_check(session):
            return
        await _seed_base(session, "employment_type.csv", EmploymentType)
        await _seed_base(session, "loan_status.csv", LoanStatus)
        await _seed_products(session)
        await _seed_profiles(session)
        await _seed_loans(session)
        await session.commit()


async def main() -> None:
    db_dependency.init()
    try:
        await seed_data()
    finally:
        await db_dependency.close()


if __name__ == "__main__":
    asyncio.run(main())
