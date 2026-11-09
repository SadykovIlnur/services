from dataclasses import dataclass, field

import httpx
from fastapi import status

from app.constants import (
    PIONEER_CREDIT_PRODUCTS,
    PRODUCTS_ENDPOINT,
    REPEATER_CREDIT_PRODUCTS,
    USER_DATA_ENDPOINT
)
from app.schemas.product import CreditProduct


@dataclass
class DataServiceMock:
    """Настраиваемый мок HTTP-ответов data-service."""

    existing_phones: set[str] = field(default_factory=set)
    fail_mode: str | None = None
    requests: list[httpx.Request] = field(default_factory=list)
    invalid_products: bool = False

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.fail_mode == "timeout":
            raise httpx.TimeoutException("timeout", request=request)
        if self.fail_mode == "5xx":
            return httpx.Response(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE
            )
        if self.fail_mode == "4xx":
            return httpx.Response(
                status_code=status.HTTP_400_BAD_REQUEST,
                json={"detail": "bad request"},
            )
        if request.url.path == USER_DATA_ENDPOINT:
            return self._get_user_data(request)
        if request.url.path == PRODUCTS_ENDPOINT:
            return self._get_products(request)
        return httpx.Response(status_code=status.HTTP_404_NOT_FOUND)

    def _get_user_data(self, request: httpx.Request) -> httpx.Response:
        phone = request.url.params.get("phone")
        if phone in self.existing_phones:
            return httpx.Response(
                status_code=status.HTTP_200_OK,
                json={
                    "phone": phone,
                    "profile": {
                        "age": 30,
                        "monthly_income": 80_000,
                        "employment_type": "full_time",
                        "has_property": True,
                    },
                    "history": [],
                },
            )
        return httpx.Response(
            status_code=status.HTTP_404_NOT_FOUND,
            json={"detail": "Такого клиента не существует."},
        )

    def _get_products(self, request: httpx.Request) -> httpx.Response:
        if self.invalid_products:
            return httpx.Response(
                status_code=status.HTTP_200_OK,
                json={"available_products": "not list"},
            )
        flow_type = request.url.params.get("flow_type")
        products = (
            REPEATER_CREDIT_PRODUCTS
            if flow_type == "repeater"
            else PIONEER_CREDIT_PRODUCTS
        )
        return httpx.Response(
            status_code=status.HTTP_200_OK, json=products
        )


class FakeRedisClient:
    """In-memory замена RedisClient."""

    def __init__(self) -> None:
        self._storage: dict[str, list[CreditProduct]] = {}
        self.fail_get: bool = False
        self.fail_set: bool = False

    async def get_products(self, flow_type: str) -> list[CreditProduct] | None:
        if self.fail_get:
            return None
        return self._storage.get(flow_type)

    async def set_products(
        self, flow_type: str, product_list: list[CreditProduct]
    ) -> None:
        if self.fail_set:
            return
        self._storage[flow_type] = list(product_list)

    def get_stored(self, flow_type: str) -> list[CreditProduct] | None:
        return self._storage.get(flow_type)

    async def close(self) -> None:
        self._storage.clear()

    def seed(self, flow_type: str, products: list[CreditProduct]) -> None:
        self._storage[flow_type] = list(products)
