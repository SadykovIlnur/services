import httpx
import pytest
from fastapi import HTTPException, status

from app.config.config import DataServiceConfig
from app.constants import PIONEER, PIONEER_CREDIT_PRODUCTS, PRODUCTS_ENDPOINT
from tests.constants import TEST_PHONE
from tests.unit.handlers import (
    bad_request,
    not_found,
    ok,
    raises,
    sequence,
    static,
    unavailable,
    with_requests,
)
from tests.unit.helpers import make_client


pytestmark = pytest.mark.asyncio


class TestUserExistance:
    """Корректная работа метода user_existance."""

    async def test_user_existance_returns_true(
        self,
        config: DataServiceConfig
    ) -> None:
        """Возвращает True при ответе 200. """
        async with make_client(config, ok()) as client:
            assert await client.user_existance(TEST_PHONE) is True

    async def test_user_existance_returns_false(
        self,
        config: DataServiceConfig
    ) -> None:
        """Возвращает False при ответе 404. """
        async with make_client(config, not_found()) as client:
            assert await client.user_existance(TEST_PHONE) is False

    async def test_retries_and_raises_502(
        self,
        config: DataServiceConfig
    ) -> None:
        """Возвращает ошибку 502 после ретраев."""
        handler, requests = with_requests(unavailable())

        async with make_client(config, handler) as client:
            with pytest.raises(HTTPException) as exception:
                await client.user_existance(TEST_PHONE)

        assert exception.value.status_code == status.HTTP_502_BAD_GATEWAY
        assert len(requests) == config.retries.max_attempts

    async def test_retries_on_timeout_and_raises_502(
        self,
        config: DataServiceConfig
    ) -> None:
        """Возвращает ошибку 502 после таймаута. """
        handler, requests = with_requests(raises(httpx.TimeoutException))

        async with make_client(config, handler) as client:
            with pytest.raises(HTTPException) as exception:
                await client.user_existance(TEST_PHONE)

        assert exception.value.status_code == status.HTTP_502_BAD_GATEWAY
        assert len(requests) == config.retries.max_attempts

    async def test_no_retry_on_4xx(self, config: DataServiceConfig) -> None:
        """4xx не ретраится, ошибка 502."""
        handler, requests = with_requests(bad_request())

        async with make_client(config, handler) as client:
            with pytest.raises(HTTPException) as exception:
                await client.user_existance(TEST_PHONE)

        assert exception.value.status_code == status.HTTP_502_BAD_GATEWAY
        assert len(requests) == 1

    async def test_succeeds_on_second_attempt(
        self,
        config: DataServiceConfig,
    ) -> None:
        """Первый ответ 5xx, второй — 200."""
        handler, requests = with_requests(
            sequence(
                httpx.Response(status.HTTP_503_SERVICE_UNAVAILABLE),
                httpx.Response(status.HTTP_200_OK, json={}),
            )
        )

        async with make_client(config, handler) as client:
            assert await client.user_existance(TEST_PHONE) is True

        assert len(requests) == 2

    async def test_http_error(
        self,
        config: DataServiceConfig,
    ) -> None:
        """Сетевая ошибка (httpx.HTTPError); ошибка 502."""
        handler, requests = with_requests(raises(httpx.ConnectError))

        async with make_client(config, handler) as client:
            with pytest.raises(HTTPException) as exception:
                await client.user_existance(TEST_PHONE)

        assert exception.value.status_code == status.HTTP_502_BAD_GATEWAY
        assert len(requests) == config.retries.max_attempts


class TestGetProducts:
    """Корректная работа метода get_products."""

    async def test_get_products_returns_credit_products(
        self,
        config: DataServiceConfig,
    ) -> None:
        """Парсит список CreditProduct и передаёт flow_type."""
        handler, requests = with_requests(ok(PIONEER_CREDIT_PRODUCTS))

        async with make_client(config, handler) as client:
            products = await client.get_products(PIONEER)

        assert len(products) == len(PIONEER_CREDIT_PRODUCTS)
        assert {product.name for product in products} == {
            product["name"] for product in PIONEER_CREDIT_PRODUCTS
        }
        assert requests[0].url.path == PRODUCTS_ENDPOINT
        assert requests[0].url.params.get("flow_type") == PIONEER

    async def test_get_products_retries(
        self,
        config: DataServiceConfig
    ) -> None:
        """5xx при запросе продуктов; ошибка 502."""
        handler, requests = with_requests(unavailable())

        async with make_client(config, handler) as client:
            with pytest.raises(HTTPException) as exception:
                await client.get_products(PIONEER)

        assert exception.value.status_code == status.HTTP_502_BAD_GATEWAY
        assert len(requests) == config.retries.max_attempts

    async def test_get_products_invalid_products(
        self,
        config: DataServiceConfig,
    ) -> None:
        """Невалидные данные от /api/products; ошибка 502."""
        handler = ok({"available_products": "not list"})

        async with make_client(config, handler) as client:
            with pytest.raises(HTTPException) as exception:
                await client.get_products(PIONEER)

        assert exception.value.status_code == status.HTTP_502_BAD_GATEWAY

    async def test_get_products_4xx_error(
        self,
        config: DataServiceConfig,
    ) -> None:
        """4xx при запросе продуктов; ошибка 502."""
        handler, requests = with_requests(bad_request())

        async with make_client(config, handler) as client:
            with pytest.raises(HTTPException) as exception:
                await client.get_products(PIONEER)

        assert exception.value.status_code == status.HTTP_502_BAD_GATEWAY
        assert len(requests) == 1

    async def test_get_products_succeeds_on_second_attempt(
        self,
        config: DataServiceConfig,
    ) -> None:
        """Первый ответ 5xx, второй — 200."""
        handler, requests = with_requests(
            sequence(
                httpx.Response(status.HTTP_503_SERVICE_UNAVAILABLE),
                httpx.Response(status.HTTP_200_OK, json=[]),
            )
        )
        async with make_client(config, handler) as client:
            products = await client.get_products(PIONEER)
        assert products == []
        assert len(requests) == 2

    async def test_get_products_http_error(
        self,
        config: DataServiceConfig,
    ) -> None:
        """Сетевая ошибка (ConnectError); ошибка 502."""
        wrapped, requests = with_requests(raises(httpx.ConnectError))
        async with make_client(config, wrapped) as client:
            with pytest.raises(HTTPException) as exception:
                await client.get_products(PIONEER)
        assert exception.value.status_code == status.HTTP_502_BAD_GATEWAY
        assert len(requests) == config.retries.max_attempts

    async def test_get_products_invalid_json(
        self,
        config: DataServiceConfig,
    ) -> None:
        """Невалидный JSON в ответе; ошибка 502."""
        handler = static(
            httpx.Response(
                status_code=status.HTTP_200_OK,
                content=b"<html>not json</html>",
            )
        )
        async with make_client(config, handler) as client:
            with pytest.raises(HTTPException) as exception:
                await client.get_products(PIONEER)
        assert exception.value.status_code == status.HTTP_502_BAD_GATEWAY
