from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.service import app


@pytest.fixture
def client() -> Iterator[TestClient]:
    """Создаёт тестовый клиент."""
    with TestClient(app) as test_client:
        yield test_client
