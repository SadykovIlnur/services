from collections.abc import Iterator

import pytest

from app.api.v1.products import _phones_base


@pytest.fixture(autouse=True)
def reset_phones_storage() -> Iterator[None]:
    """Очищает хранилище телефонов до и после каждого теста."""
    _phones_base.clear()
    yield
    _phones_base.clear()
