from datetime import UTC, date, datetime
from typing import Any

from app.config.config import DataServiceConfig, RetriesConfig
from app.constants import FULL_TIME
from tests.constants import PHONE


def make_profile(**overrides: Any) -> dict[str, Any]:
    """Формирует словарь DataServiceProfile с данными клиента для запросов."""
    data = {
        "age": 28,
        "monthly_income": 45_000,
        "employment_type": FULL_TIME,
        "has_property": True,
    }
    data.update(overrides)
    return data


def make_user_data(**overrides: Any) -> dict[str, Any]:
    """Формирует словарь UserData с данными клиента для запросов."""
    data = {
        "phone": PHONE,
        "age": 28,
        "monthly_income": 45_000,
        "employment_type": FULL_TIME,
        "has_property": True,
    }
    data.update(overrides)
    return data


def today() -> date:
    """Текущая дата в UTC."""
    return datetime.now(tz=UTC).date()


def data_service_config() -> DataServiceConfig:
    """Конфиг интеграции с data-service."""
    return DataServiceConfig(
        base_url="http://data-service",
        timeout=1.0,
        retries=RetriesConfig(max_attempts=2, delay=0.0),
    )
