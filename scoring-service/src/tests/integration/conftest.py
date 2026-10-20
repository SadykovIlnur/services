import pytest
from fastapi.testclient import TestClient

from app.service import app


@pytest.fixture
def client() -> TestClient:
    """Создаёт тестовый клиент."""
    return TestClient(app)
