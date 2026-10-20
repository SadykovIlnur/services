import pytest
from fastapi import status
from httpx import AsyncClient

from app.constants import PIONEER, REPEATER

pytestmark = pytest.mark.asyncio


async def test_post_products_pioneer(client: AsyncClient):
    """Получение списка кредитных продуктов новым клиентом."""
    response = await client.post(
        "/api/products",
        json={"phone": "79123456789"},
    )
    data = response.json()
    assert response.status_code == status.HTTP_200_OK
    assert data["flow_type"] == PIONEER
    assert len(data["available_products"]) == 3
    assert {name["name"] for name in data["available_products"]} == {
        "MicroLoan",
        "QuickMoney",
        "ConsumerLoan",
    }


async def test_post_products_repeater(client: AsyncClient):
    """Получение списка кредитных продуктов повторно."""
    json_data = {"phone": "79123456789"}
    await client.post("/api/products", json=json_data)
    response = await client.post("/api/products", json=json_data)
    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {
        "flow_type": REPEATER,
        "available_products": [],
    }


@pytest.mark.parametrize(
    "phone",
    [
        pytest.param({"phone": "7123456789"}, id="10_digits"),
        pytest.param({"phone": "712345678910"}, id="12_digits"),
        pytest.param({"phone": "99123456789"}, id="first_digit_not_7"),
        pytest.param({"phone": "7qwertyuiop"}, id="non_digits"),
        pytest.param({"phone": ""}, id="no_phone"),
        pytest.param({}, id="missing_field"),
    ],
)
async def test_post_products_validation_error(
    client: AsyncClient,
    phone: dict[str, str],
):
    """Провальные запросы с неправильным номером телефона."""
    response = await client.post("/api/products", json=phone)
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
