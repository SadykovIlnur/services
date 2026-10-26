import asyncio
from collections.abc import AsyncGenerator, Callable

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient

from app.api.v1 import get_user_data, put_user_data
from app.schemas.loan_history import LoanHistory
from app.schemas.profile import Profile
from app.service import app
from app.storage.in_memory_storage import InMemoryStorage
from app.storage.initial_test_datas import init_test_storage


@pytest.fixture
def client() -> TestClient:
    """Создаёт тестовый клиент."""
    return TestClient(app)


@pytest_asyncio.fixture(autouse=True)
async def isolated_storage(
    monkeypatch: pytest.MonkeyPatch
) -> AsyncGenerator[InMemoryStorage, None]:
    """
    Изолированное хранилище для интеграционных тестов.
    Создает, наполняет хранилище клиентов для каждого теста.
    """
    test_storage = InMemoryStorage()
    monkeypatch.setattr(get_user_data, "in_memory_storage", test_storage)
    monkeypatch.setattr(put_user_data, "in_memory_storage", test_storage)
    yield test_storage

@pytest.fixture
def seed_storage(
    isolated_storage: InMemoryStorage,
) -> Callable[[list[tuple[str, Profile, list[LoanHistory]]]], None]:
    """Наполненяет хранилища конкретными данными."""

    def _seed(
        profiles: list[tuple[str, Profile, list[LoanHistory]]],
    ) -> None:
        asyncio.run(isolated_storage.save_profiles(profiles))

    return _seed
