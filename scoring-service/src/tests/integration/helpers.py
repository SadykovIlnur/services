from typing import Any

from app.constants import FULL_TIME
from tests.constants import PHONE


def make_user_data(**overrides: Any) -> dict[str, Any]:
    """Формирует словарь с данными клиента для запросов."""
    data = {
        "phone": PHONE,
        "age": 28,
        "monthly_income": 45_000,
        "employment_type": FULL_TIME,
        "has_property": True,
    }
    data.update(overrides)
    return data


def make_product(
    name: str,
    *,
    max_amount: int = 100_000,
    term_days: int = 30,
    interest_rate_daily: float | str = 2.0,
) -> dict[str, Any]:
    """Формирует словарь с описанием кредитного продукта для запросов."""
    return {
        "name": name,
        "max_amount": max_amount,
        "term_days": term_days,
        "interest_rate_daily": interest_rate_daily,
    }
