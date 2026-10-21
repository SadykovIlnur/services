from collections.abc import AsyncGenerator

import pytest_asyncio

from app.storage.in_memory_storage import in_memory_storage
from app.storage.initial_test_datas import init_test_storage


@pytest_asyncio.fixture(autouse=True)
async def reset_in_memory_storage() -> AsyncGenerator[None, None]:
    """
    Очищает хранилище клиентов до и после каждого теста;
    наполняет тестовыми данными перед каждым тестом.
    """
    await in_memory_storage.clear()
    await init_test_storage(in_memory_storage)
    yield
    await in_memory_storage.clear()
