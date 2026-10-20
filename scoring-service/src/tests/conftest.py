from collections.abc import Iterator

import pytest

from app.api.v1.scoring import _credit_client_base


@pytest.fixture(autouse=True)
def reset_clients_storage() -> Iterator[None]:
    """Очищает хранилище клиентов до и после каждого теста."""
    _credit_client_base.clear()
    yield
    _credit_client_base.clear()
