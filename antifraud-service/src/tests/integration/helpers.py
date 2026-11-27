from datetime import date
from typing import Any

from app.constants import OPEN
from tests.constants import PHONE


def _make_loan_id(phone: str, issue_date: date, suffix: str = "120000") -> str:
    """Формирует loan_id."""
    return f"loan_{phone}_{issue_date.strftime('%Y%m%d')}{suffix}"


def make_loan(
    phone: str = PHONE,
    *,
    issue_date: date,
    product_name: str = "MicroLoan",
    amount: int = 30_000,
    term_days: int = 30,
    status: str = OPEN,
    close_date: date | None = None,
) -> dict[str, Any]:
    """Формирует запись кредитной истории."""
    return {
        "loan_id": _make_loan_id(phone, issue_date),
        "product_name": product_name,
        "amount": amount,
        "issue_date": issue_date.isoformat(),
        "term_days": term_days,
        "status": status,
        "close_date": close_date.isoformat() if close_date else None,
    }
