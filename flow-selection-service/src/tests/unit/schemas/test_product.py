from typing import Any, cast

import pytest
from pydantic import ValidationError

from app.schemas.product import ProductResponse


def test_product_response_rejects_invalid_flow_type() -> None:
    """Схема корректно обрабатывает невалидный flow_type."""
    with pytest.raises(ValidationError):
        ProductResponse(flow_type=cast(Any, "invalid"), available_products=[])
