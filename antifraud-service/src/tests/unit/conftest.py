from collections.abc import Callable, AsyncGenerator
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
import pytest_asyncio

from app.clients.redis_client import RedisClient
from app.constants import CLOSED
from app.schemas.credit_client import DataServiceProfile, UserData
from app.schemas.credit_history import CreditHistory
from tests.helpers import make_profile, make_user_data
from tests.unit.helpers import make_redis_client


@pytest.fixture
def user_data_factory() -> Callable[..., UserData]:
    """Фабрика валидных UserData с возможностью переопределить поля."""
    def factory(**overrides: Any) -> UserData:
        return UserData(**make_user_data(**overrides))

    return factory


@pytest.fixture
def credit_history_factory():
    """Фикстура-фабрика для создания объектов CreditHistory."""
    def create(**overrides: Any):
        today = datetime.now(tz=UTC).date()
        default_issue_date = today - timedelta(days=100)
        default_close_date = today - timedelta(days=75)
        credit_history: dict[str, Any] = {
            "loan_id": "loan_79123456789_20240115120000",
            "product_name": "MicroLoan",
            "amount": 100_000,
            "issue_date": default_issue_date,
            "term_days": 30,
            "status": CLOSED,
            "close_date": default_close_date,
        }
        credit_history.update(overrides)
        return CreditHistory(**credit_history)
    return create


@pytest.fixture
def data_service_profile_factory() -> Callable[..., DataServiceProfile]:
    """Фабрика валидных DataServiceProfile с возможностью override."""
    def factory(**overrides: Any) -> DataServiceProfile:
        return DataServiceProfile(**make_profile(**overrides))

    return factory


@pytest_asyncio.fixture
async def redis_client() -> AsyncGenerator[RedisClient, None]:
    """Отдаёт RedisClient и закрывает его после теста."""
    client = make_redis_client()
    yield client
    await client.close()
