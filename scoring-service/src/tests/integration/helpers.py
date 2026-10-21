import asyncio
from typing import Any

from app.constants import FULL_TIME
from app.storage.in_memory_storage import ClientStorage, in_memory_storage


def make_user_data(**overrides: Any) -> dict[str, Any]:
    """Формирует словарь с данными клиента для запросов."""
    data = {
        "phone": "79123456789",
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


def get_client_or_fail(phone: str) -> ClientStorage:
    """Возвращает клиента из хранилища; падает, если его нет."""
    client = asyncio.run(in_memory_storage.get_client(phone))
    assert client is not None, "Такого клиента нет в базе."
    return client
