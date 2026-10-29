import pytest
from fastapi import status
from fastapi.testclient import TestClient

from app.constants import (
    PIONEER,
    PIONEER_CREDIT_PRODUCTS,
    REPEATER,
    REPEATER_CREDIT_PRODUCTS,
)
from tests.constants import EXISTING_PHONE, TEST_PHONE
from tests.integration.mocks import DataServiceMock


def test_post_products_pioneer(
    client: TestClient,
    data_service_mock: DataServiceMock,
) -> None:
    """Получение списка кредитных продуктов новым клиентом."""
    response = client.post(
        "/api/products",
        json={"phone": TEST_PHONE},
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
    assert len(data_service_mock.requests) == 1
    assert (
        data_service_mock.requests[0].url.params.get("phone")
        == TEST_PHONE
    )


def test_post_products_repeater(
    client: TestClient,
    data_service_mock: DataServiceMock,
) -> None:
    """Получение списка кредитных продуктов repeater-клиентом."""
    data_service_mock.existing_phones.add(EXISTING_PHONE)
    response = client.post("/api/products", json={"phone": EXISTING_PHONE})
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
    assert len(data_service_mock.requests) == 1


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
    client: TestClient,
    data_service_mock: DataServiceMock,
    phone: dict[str, str],
) -> None:
    """Провальные запросы с неправильным номером телефона."""
    response = client.post("/api/products", json=phone)

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert data_service_mock.requests == []


@pytest.mark.parametrize("fail_mode", ["5xx", "timeout"])
def test_post_products_data_service_unavailable(
    client: TestClient,
    data_service_mock: DataServiceMock,
    fail_mode: str,
) -> None:
    """5xx/таймаут от data-service. Ошибка 502."""
    data_service_mock.fail_mode = fail_mode

    response = client.post(
        "/api/products", json={"phone": TEST_PHONE}
    )

    assert response.status_code == status.HTTP_502_BAD_GATEWAY
    assert len(data_service_mock.requests) == 2


def test_post_products_data_service_4xx(
    client: TestClient,
    data_service_mock: DataServiceMock,
) -> None:
    """Ошибки 4xx; без ретраев; возврат 502."""
    data_service_mock.fail_mode = "4xx"

    response = client.post("/api/products", json={"phone": TEST_PHONE})

    assert response.status_code == status.HTTP_502_BAD_GATEWAY
    assert len(data_service_mock.requests) == 1
