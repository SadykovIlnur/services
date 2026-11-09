import pytest
from fastapi import status
from fastapi.testclient import TestClient

from app.constants import (
    PIONEER,
    PIONEER_CREDIT_PRODUCTS,
    REPEATER,
    REPEATER_CREDIT_PRODUCTS,
    PRODUCTS_ENDPOINT,
    USER_DATA_ENDPOINT
)
from app.schemas.product import CreditProduct
from tests.constants import EXISTING_PHONE, TEST_PHONE
from tests.integration.mocks import DataServiceMock, FakeRedisClient


class TestProductsSuccess:
    """Успешные запросы."""

    def test_post_products_pioneer(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """
        Получение списка кредитных продуктов новым клиентом (+ кэширование).
        """
        response = client.post("/api/products", json={"phone": TEST_PHONE})
        data = response.json()
        user_request, products_request = data_service_mock.requests

        assert response.status_code == status.HTTP_200_OK
        assert data["flow_type"] == PIONEER
        assert len(data["available_products"]) == len(PIONEER_CREDIT_PRODUCTS)
        assert {
            product_name["name"] for product_name in data["available_products"]
        } == {
            "MicroLoan",
            "QuickMoney",
            "ConsumerLoan",
        }
        assert len(data_service_mock.requests) == 2
        assert user_request.url.path == USER_DATA_ENDPOINT
        assert user_request.url.params.get("phone") == TEST_PHONE
        assert products_request.url.path == PRODUCTS_ENDPOINT
        assert products_request.url.params.get("flow_type") == PIONEER

    def test_post_products_repeater(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """
        Получение списка кредитных продуктов repeater-клиентом (+ кэширование).
        """
        data_service_mock.existing_phones.add(EXISTING_PHONE)

        response = client.post("/api/products", json={"phone": EXISTING_PHONE})
        data = response.json()
        user_request, products_request = data_service_mock.requests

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
        assert len(data_service_mock.requests) == 2
        assert user_request.url.path == USER_DATA_ENDPOINT
        assert user_request.url.params.get("phone") == EXISTING_PHONE
        assert products_request.url.path == PRODUCTS_ENDPOINT
        assert products_request.url.params.get("flow_type") == REPEATER

    def test_post_products_uses_cache(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
        fake_redis_client: FakeRedisClient,
    ) -> None:
        """При наличии кеша /api/products не вызывается."""
        fake_redis_client.seed(
            PIONEER,
            [
                CreditProduct.model_validate(product)
                for product in PIONEER_CREDIT_PRODUCTS
            ],
        )

        response = client.post("/api/products", json={"phone": TEST_PHONE})
        data = response.json()

        assert response.status_code == status.HTTP_200_OK
        assert data["flow_type"] == PIONEER
        assert len(data["available_products"]) == len(PIONEER_CREDIT_PRODUCTS)
        assert len(data_service_mock.requests) == 1
        assert data_service_mock.requests[0].url.path == USER_DATA_ENDPOINT

    def test_post_products_set_in_cache(
        self,
        client: TestClient,
        fake_redis_client: FakeRedisClient,
    ) -> None:
        """После первого запроса продукты оказываются в кэше."""
        initial_products = fake_redis_client.get_stored(PIONEER)

        response = client.post("/api/products", json={"phone": TEST_PHONE})
        cached_products = fake_redis_client.get_stored(PIONEER)

        assert initial_products is None
        assert response.status_code == status.HTTP_200_OK
        assert cached_products is not None
        assert {product.name for product in cached_products} == {
            "MicroLoan",
            "QuickMoney",
            "ConsumerLoan",
        }

    def test_post_products_cache_isolated_by_flow_type(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
        fake_redis_client: FakeRedisClient,
    ) -> None:
        """Закэшированные pioneer-продукты не подменяют repeater-ответ."""
        fake_redis_client.seed(
            PIONEER,
            [
                CreditProduct.model_validate(product)
                for product in PIONEER_CREDIT_PRODUCTS
            ],
        )
        data_service_mock.existing_phones.add(EXISTING_PHONE)

        response = client.post("/api/products", json={"phone": EXISTING_PHONE})
        data = response.json()

        assert response.status_code == status.HTTP_200_OK
        assert data["flow_type"] == REPEATER
        assert {
            product["name"] for product in data["available_products"]
        } == {
            "LoyaltyLoan",
            "AdvantagePlus",
            "PrimeCredit",
        }
        assert len(data_service_mock.requests) == 2
        assert data_service_mock.requests[1].url.path == PRODUCTS_ENDPOINT
        assert (
            data_service_mock.requests[1].url.params.get("flow_type")
            == REPEATER
        )

    def test_post_products_redis_get_failure(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
        fake_redis_client: FakeRedisClient,
    ) -> None:
        """
        При сбое Redis сервис идёт в data-service сам (данные попадают в кэш).
        """
        fake_redis_client.fail_get = True

        response = client.post("/api/products", json={"phone": TEST_PHONE})
        cached_data = fake_redis_client.get_stored(PIONEER)

        assert response.status_code == status.HTTP_200_OK
        assert response.json()["flow_type"] == PIONEER
        assert len(data_service_mock.requests) == 2
        assert data_service_mock.requests[1].url.path == PRODUCTS_ENDPOINT
        assert cached_data is not None
        assert {product.name for product in cached_data} == {
            "MicroLoan",
            "QuickMoney",
            "ConsumerLoan",
        }

    def test_post_products_redis_full_outage(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
        fake_redis_client: FakeRedisClient,
    ) -> None:
        """
        При сбое Redis сервис идёт в data-service сам (данные не кэшируются).
        """
        fake_redis_client.fail_get = True
        fake_redis_client.fail_set = True

        response = client.post("/api/products", json={"phone": TEST_PHONE})

        assert response.status_code == status.HTTP_200_OK
        assert response.json()["flow_type"] == PIONEER
        assert len(data_service_mock.requests) == 2
        assert data_service_mock.requests[1].url.path == PRODUCTS_ENDPOINT
        assert fake_redis_client.get_stored(PIONEER) is None

    def test_post_products_second_request_uses_cache(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
        fake_redis_client: FakeRedisClient,
    ) -> None:
        """
        Первый запрос наполняет кэш; второй берёт данные из кэша.
        """
        first_response = client.post(
            "/api/products", json={"phone": TEST_PHONE}
        )
        second_response = client.post(
            "/api/products", json={"phone": TEST_PHONE}
        )

        assert first_response.status_code == status.HTTP_200_OK
        assert second_response.status_code == status.HTTP_200_OK
        assert second_response.json() == first_response.json()
        assert len(data_service_mock.requests) == 3
        assert data_service_mock.requests[1].url.path == PRODUCTS_ENDPOINT
        assert data_service_mock.requests[2].url.path == USER_DATA_ENDPOINT

    def test_post_products_response_contract(
        self,
        client: TestClient,
    ) -> None:
        """Проверяет структуру и типы полей ответа."""
        expected_fields = {
            "name",
            "max_amount",
            "term_days",
            "interest_rate_daily",
        }

        response = client.post("/api/products", json={"phone": TEST_PHONE})
        data = response.json()

        assert set(data.keys()) == {"flow_type", "available_products"}
        assert data["flow_type"] == PIONEER
        assert isinstance(data["available_products"], list)
        for product in data["available_products"]:
            assert set(product.keys()) == expected_fields
            assert isinstance(product["name"], str)
            assert isinstance(product["max_amount"], int)
            assert isinstance(product["term_days"], int)
            assert isinstance(product["interest_rate_daily"], str)


class TestProductsError:
    """Провальные запросы."""

    @pytest.mark.parametrize(
        "phone",
        [
            pytest.param("7123456789", id="10_digits"),
            pytest.param("712345678910", id="12_digits"),
            pytest.param("99123456789", id="first_digit_not_7"),
            pytest.param("7qwertyuiop", id="non_digits"),
            pytest.param("", id="no_phone"),
        ],
    )
    def test_post_products_validation_error(
        self,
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
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
        fail_mode: str,
    ) -> None:
        """5xx/таймаут от data-service. Ошибка 502."""
        data_service_mock.fail_mode = fail_mode

        response = client.post("/api/products", json={"phone": TEST_PHONE})

        assert response.status_code == status.HTTP_502_BAD_GATEWAY
        assert len(data_service_mock.requests) == 2

    def test_post_products_data_service_4xx(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """Ошибки 4xx; без ретраев; возврат 502."""
        data_service_mock.fail_mode = "4xx"

        response = client.post("/api/products", json={"phone": TEST_PHONE})

        assert response.status_code == status.HTTP_502_BAD_GATEWAY
        assert len(data_service_mock.requests) == 1

    def test_post_products_invalid_products(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """Невалидные данные от /api/products; ошибка 502."""
        data_service_mock.invalid_products = True

        response = client.post("/api/products", json={"phone": TEST_PHONE})

        assert response.status_code == status.HTTP_502_BAD_GATEWAY
        assert len(data_service_mock.requests) == 2

    @pytest.mark.parametrize("fail_mode", ["5xx", "timeout"])
    def test_data_service_failure_not_cached(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
        fake_redis_client: FakeRedisClient,
        fail_mode: str,
    ) -> None:
        """При ошибке data-service ничего не кэшируется."""
        data_service_mock.fail_mode = fail_mode

        response = client.post("/api/products", json={"phone": TEST_PHONE})

        assert response.status_code == status.HTTP_502_BAD_GATEWAY
        assert fake_redis_client.get_stored(PIONEER) is None
        assert fake_redis_client.get_stored(REPEATER) is None
