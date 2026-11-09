from httpx import AsyncClient

import pytest
from fastapi import status

from app.constants import PIONEER, REPEATER


async def test_get_all_products(client: AsyncClient) -> None:
    """Возвращает все продукты."""
    response = await client.get("/api/products")
    products = response.json()

    assert response.status_code == status.HTTP_200_OK
    assert len(products) == 6
    assert [product["name"] for product in products] == [
        "MicroLoan",
        "QuickMoney",
        "ConsumerLoan",
        "LoyaltyLoan",
        "AdvantagePlus",
        "PrimeCredit",
    ]


async def test_check_response_structure(client: AsyncClient) -> None:
    """Проверяет структуру и значения полей ответа."""
    response = await client.get("/api/products")
    product = response.json()[-1]

    assert set(product.keys()) == {
        "name",
        "max_amount",
        "term_days",
        "interest_rate_daily",
    }
    assert product["name"] == "PrimeCredit"
    assert product["max_amount"] == 240_000
    assert product["term_days"] == 120
    assert float(product["interest_rate_daily"]) == 1.4


@pytest.mark.parametrize(
    ("flow_type", "product_names"),
    [
        (PIONEER, ["MicroLoan", "QuickMoney", "ConsumerLoan"]),
        (REPEATER, ["LoyaltyLoan", "AdvantagePlus", "PrimeCredit"]),
    ],
)
async def test_get_flow_type_products(
    client: AsyncClient,
    flow_type: str,
    product_names: list[str],
) -> None:
    """Возвращает продукты определенного flow_type."""
    response = await client.get(
        "/api/products", params={"flow_type": flow_type}
    )
    products = response.json()

    assert response.status_code == status.HTTP_200_OK
    assert len(products) == 3
    assert [product["name"] for product in products] == product_names


async def test_get_products_with_invalid_flow_type(
    client: AsyncClient
) -> None:
    """Провальные запросы с невалидным flow_type."""
    response = await client.get(
        "/api/products", params={"flow_type": "flow_type"}
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
