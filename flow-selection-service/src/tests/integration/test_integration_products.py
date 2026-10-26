import pytest
from fastapi import status
from fastapi.testclient import TestClient

from app.constants import (
    PIONEER,
    PIONEER_CREDIT_PRODUCTS,
    REPEATER,
    REPEATER_CREDIT_PRODUCTS,
)


def test_post_products_pioneer(client: TestClient) -> None:
    """Получение списка кредитных продуктов новым клиентом."""
    response = client.post(
        "/api/products",
        json={"phone": "79123456789"},
    )
    data = response.json()

    assert response.status_code == status.HTTP_200_OK
    assert data["flow_type"] == PIONEER
    assert len(data["available_products"]) == len(PIONEER_CREDIT_PRODUCTS)
    assert {name["name"] for name in data["available_products"]} == {
        "MicroLoan",
        "QuickMoney",
        "ConsumerLoan",
    }


def test_post_products_repeater(client: TestClient) -> None:
    """Получение списка кредитных продуктов repeater-клиентом."""
    json_data = {"phone": "79123456789"}

    client.post("/api/products", json=json_data)
    response = client.post("/api/products", json=json_data)
    data = response.json()

    assert response.status_code == status.HTTP_200_OK
    assert data["flow_type"] == REPEATER
    assert len(data["available_products"]) == len(REPEATER_CREDIT_PRODUCTS)
    assert {
        product_name["name"] for product_name in data["available_products"]
    } == {
        "LoyaltyLoan",
        "AdvantagePlus",
        "PrimeCredit",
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
def test_post_products_validation_error(
    client: TestClient, phone: dict[str, str],
) -> None:
    """Провальные запросы с неправильным номером телефона."""
    response = client.post("/api/products", json=phone)

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
