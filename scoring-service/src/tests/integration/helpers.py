import json
from typing import Any
from unittest.mock import AsyncMock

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


def get_kafka_call(mock_producer: AsyncMock) -> dict[str, Any]:
    """Извлекает параметры последнего вызова send_and_wait."""
    assert mock_producer.send_and_wait.called, "Kafka send_and_wait не был вызван"
    call = mock_producer.send_and_wait.call_args
    topic = call.args[0] if call.args else call.kwargs["topic"]
    key = call.kwargs["key"]
    value = call.kwargs["value"]
    return {
        "topic": topic,
        "key": key.decode("utf-8") if isinstance(key, bytes) else key,
        "message": json.loads(
            value.decode("utf-8") if isinstance(value, bytes) else value
        ),
    }
