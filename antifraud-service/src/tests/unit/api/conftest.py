import pytest

from app.service import app

@pytest.fixture(autouse=True)
def _clear_dependency_overrides():
    """Сбрасывает dependency_overrides после каждого теста."""
    yield
    app.dependency_overrides.clear()
