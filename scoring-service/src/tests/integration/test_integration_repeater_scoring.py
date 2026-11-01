from decimal import Decimal
from unittest.mock import AsyncMock

import pytest
from fastapi import status
from fastapi.testclient import TestClient

from app.constants import (
    ACCEPTED,
    ADVANTAGE_PLUS,
    LOYALTY_LOAN,
    OPEN,
    PRIME_CREDIT,
    REJECTED,
    REPEATER_ACCEPTED,
)
from tests.mocks import DataServiceMock
from tests.integration.helpers import (
    get_kafka_call,
    make_product as _product,
)


class TestRepeaterAccepted:
    """Успешные запросы (ACCEPTED)."""

    def test_accepted_with_best_product(self, client: TestClient) -> None:
        """
        Максимальное кол-во баллов. Выбирается лучший продукт (79111111111).
        """
        request_data = {
            "phone": "79111111111",
            "products": [
                _product(LOYALTY_LOAN),
                _product(ADVANTAGE_PLUS),
                _product(PRIME_CREDIT),
            ],
        }

        response = client.post("/api/scoring/repeater", json=request_data)
        response_data = response.json()

        assert response.status_code == status.HTTP_200_OK
        assert response_data["decision"] == ACCEPTED
        assert response_data["product"]["name"] == PRIME_CREDIT

    def test_accepted_with_average_product(self, client: TestClient) -> None:
        """8 баллов. Выбирается средний продукт.(79111111112)."""
        request_data = {
            "phone": "79111111112",
            "products": [
                _product(LOYALTY_LOAN),
                _product(ADVANTAGE_PLUS),
                _product(PRIME_CREDIT),
            ],
        }

        response = client.post("/api/scoring/repeater", json=request_data)
        response_data = response.json()

        assert response.status_code == status.HTTP_200_OK
        assert response_data["decision"] == ACCEPTED
        assert response_data["product"]["name"] == ADVANTAGE_PLUS

    def test_accepted_with_low_product(self, client: TestClient) -> None:
        """7 баллов. Выбирается худший продукт. (79111111113)."""
        request_data = {
            "phone": "79111111113",
            "products": [
                _product(LOYALTY_LOAN),
                _product(ADVANTAGE_PLUS),
                _product(PRIME_CREDIT),
            ],
        }

        response = client.post("/api/scoring/repeater", json=request_data)
        response_data = response.json()

        assert response.status_code == status.HTTP_200_OK
        assert response_data["decision"] == ACCEPTED
        assert response_data["product"]["name"] == LOYALTY_LOAN

    def test_accepted_with_open_credit(self, client: TestClient) -> None:
        request_data = {
            "phone": "79111111131",
            "products": [
                _product(LOYALTY_LOAN),
                _product(ADVANTAGE_PLUS),
                _product(PRIME_CREDIT),
            ],
        }

        response = client.post("/api/scoring/repeater", json=request_data)

        assert response.status_code == status.HTTP_200_OK
        assert response.json()["decision"] == ACCEPTED
        assert response.json()["product"]["name"] == PRIME_CREDIT

    def test_response_data_returns_request(self, client: TestClient) -> None:
        """Поля продукта в ответе и запросе совпадают."""
        credit_product = _product(
            LOYALTY_LOAN,
            max_amount=111_111,
            term_days=11,
            interest_rate_daily="1.5",
        )
        request_data = {
            "phone": "79111111111",
            "products": [credit_product],
        }

        response = client.post("/api/scoring/repeater", json=request_data)
        response_data = response.json()

        assert response.status_code == status.HTTP_200_OK
        assert response_data["decision"] == ACCEPTED
        assert response_data["product"]["name"] == LOYALTY_LOAN
        assert response_data["product"]["max_amount"] == 111_111
        assert response_data["product"]["term_days"] == 11
        assert Decimal(
            str(response_data["product"]["interest_rate_daily"])
        ) == Decimal("1.5")


class TestRepeaterRejected:
    """Успешные запросы (REJECTED)."""

    def test_rejected_when_age_under_18(self, client: TestClient) -> None:
        """Возраст менее 18 лет. (79111111114)"""
        request_data = {
            "phone": "79111111114",
            "products": [_product(LOYALTY_LOAN)],
        }

        response = client.post("/api/scoring/repeater", json=request_data)

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"decision": REJECTED, "product": None}

    def test_rejected_180_days_rule(self, client: TestClient) -> None:
        """Есть открытый кредит. (79111111115)"""
        request_data = {
            "phone": "79111111115",
            "products": [_product(LOYALTY_LOAN)],
        }

        response = client.post("/api/scoring/repeater", json=request_data)

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"decision": REJECTED, "product": None}

    def test_rejected_when_closed_overdue(self, client: TestClient) -> None:
        """Просрочка в истории. (79111111117)"""
        request_data = {
            "phone": "79111111117",
            "products": [_product(LOYALTY_LOAN)],
        }

        response = client.post("/api/scoring/repeater", json=request_data)

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"decision": REJECTED, "product": None}

    def test_rejected_when_open_overdue(self, client: TestClient) -> None:
        """Просрочка в истории. (79211111121)"""
        request_data = {
            "phone": "79211111121",
            "products": [_product(LOYALTY_LOAN)],
        }

        response = client.post("/api/scoring/repeater", json=request_data)

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"decision": REJECTED, "product": None}

    def test_rejected_when_not_enough_score(self, client: TestClient) -> None:
        """Менее 6 баллов. Нет доступных продуктов. (79111111116)"""
        request_data = {
            "phone": "79111111116",
            "products": [_product(LOYALTY_LOAN)],
        }

        response = client.post("/api/scoring/repeater", json=request_data)

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"decision": REJECTED, "product": None}

    def test_rejected_when_products_empty(self, client: TestClient) -> None:
        """Пустой список кредитных продуктов."""
        request_data = {"phone": "79111111111", "products": []}

        response = client.post("/api/scoring/repeater", json=request_data)

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"decision": REJECTED, "product": None}

    def test_rejected_when_products_have_wrong_names(
        self, client: TestClient
    ) -> None:
        """Передан неправильный список кредитных продуктов."""
        request_data = {
            "phone": "79111111111",
            "products": [_product("qwerty"), _product("ConsumerLaon")],
        }

        response = client.post("/api/scoring/repeater", json=request_data)

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"decision": REJECTED, "product": None}

    def test_returns_404_when_client_none(self, client: TestClient) -> None:
        """Клиента не существует (ошибка 404)."""
        request_data = {
            "phone": "70000000000",
            "products": [_product(LOYALTY_LOAN)],
        }

        response = client.post("/api/scoring/repeater", json=request_data)

        assert response.status_code == status.HTTP_404_NOT_FOUND


class TestRepeaterValidation:
    """Провальная валидация (ошибка 422)."""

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
    def test_invalid_phone(self, client: TestClient, phone: str) -> None:
        """Неправильно указан номер телефона."""
        request_data = {"phone": phone, "products": [_product(LOYALTY_LOAN)]}

        response = client.post("/api/scoring/repeater", json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_missing_phone(self, client: TestClient) -> None:
        """В запросе отсутствует поле phone."""
        request_data = {"products": [_product(LOYALTY_LOAN)]}

        response = client.post("/api/scoring/repeater", json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_missing_products_data(self, client: TestClient) -> None:
        """В запросе отсутствует поле products."""
        request_data = {"phone": "79111111111"}

        response = client.post("/api/scoring/repeater", json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_extra_field(self, client: TestClient) -> None:
        """В запросе передано дополнительное поле."""
        request_data = {
            "phone": "79111111111",
            "products": [_product(LOYALTY_LOAN)],
            "extra_field": "value",
        }

        response = client.post("/api/scoring/repeater", json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_invalid_request_product_field(self, client: TestClient) -> None:
        """В запросе невалидное поле interest_rate_daily в products."""
        credit_product = _product(LOYALTY_LOAN)
        credit_product["interest_rate_daily"] = "not decimal"
        request_data = {"phone": "79111111111", "products": [credit_product]}

        response = client.post("/api/scoring/repeater", json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


class TestRepeaterKafkaPublishing:
    """Публикация события repeater_accepted в Kafka."""

    def test_accepted_publishes_repeater_accepted(
        self,
        client: TestClient,
        kafka_producer_mock: AsyncMock,
    ) -> None:
        """При accepted отправляется event repeater_accepted."""
        phone = "79111111111"
        request_data = {
            "phone": phone,
            "products": [
                _product(LOYALTY_LOAN, term_days=30, max_amount=30_000)
            ],
        }

        response = client.post("/api/scoring/repeater", json=request_data)
        call = get_kafka_call(kafka_producer_mock)
        message = call["message"]
        history_entry = message["history_entry"]

        assert response.status_code == status.HTTP_200_OK
        assert response.json()["decision"] == ACCEPTED
        assert message["version"] == 1
        assert call["key"] == phone
        assert message["phone"] == phone
        assert message["event"] == REPEATER_ACCEPTED
        assert message["profile"] is None
        assert history_entry["product_name"] == LOYALTY_LOAN
        assert history_entry["amount"] == 30_000
        assert history_entry["term_days"] == 30
        assert history_entry["status"] == OPEN
        assert history_entry["close_date"] is None
        assert history_entry["loan_id"].startswith(f"loan_{phone}_")

    def test_rejected_does_not_publish(
        self,
        client: TestClient,
        kafka_producer_mock: AsyncMock,
    ) -> None:
        """При rejected сообщение в Kafka не отправляется."""
        request_data = {
            "phone": "79111111114",
            "products": [_product(LOYALTY_LOAN)],
        }
        response = client.post("/api/scoring/repeater", json=request_data)
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["decision"] == REJECTED
        assert kafka_producer_mock.send_and_wait.called is False

    def test_repeater_makes_get_before_scoring(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """Перед скорингом получает данные из /user-data."""
        phone = "79111111111"
        request_data = {
            "phone": phone,
            "products": [_product(LOYALTY_LOAN)],
        }

        client.post("/api/scoring/repeater", json=request_data)

        assert data_service_mock.get_calls == [phone]


class TestRepeaterDataServiceErrors:
    """Обработка ошибок data-service при GET."""

    def test_returns_404_when_data_service_returns_404(
        self, client: TestClient,
    ) -> None:
        """scoring-service взовращает 404, если GET-запрос вернул 404."""
        request_data = {
            "phone": "70000000000",
            "products": [_product(LOYALTY_LOAN)],
        }
        response = client.post("/api/scoring/repeater", json=request_data)

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_returns_502_when_get_fails(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """GET /user-data после всех ретраев отдаёт 502."""
        request_data = {
            "phone": "79111111111",
            "products": [_product(LOYALTY_LOAN)],
        }
        data_service_mock.fail_get(times=10)

        response = client.post("/api/scoring/repeater", json=request_data)

        assert response.status_code == status.HTTP_502_BAD_GATEWAY

    def test_retries_on_transient_5xx_then_succeeds(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """Ошибка 500 на GET, ретрай, успех."""
        phone = "79111111111"
        request_data = {"phone": phone, "products": [_product(LOYALTY_LOAN)]}
        data_service_mock.fail_get(times=1)

        response = client.post("/api/scoring/repeater", json=request_data)

        assert response.status_code == status.HTTP_200_OK
        assert response.json()["decision"] == ACCEPTED
        assert len(data_service_mock.get_calls) == 2

    def test_stops_after_max_attempts(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """Подсчет количества попыток."""
        phone = "79111111111"
        request_data = {"phone": phone, "products": [_product(LOYALTY_LOAN)]}
        data_service_mock.fail_get(times=10)

        client.post("/api/scoring/repeater", json=request_data)

        assert len(data_service_mock.get_calls) == 2

    def test_returns_502_when_transport_error(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """ConnectTimeout после всех ретраев отдаёт 502."""
        request_data = {
            "phone": "79111111111",
            "products": [_product(LOYALTY_LOAN)],
        }
        data_service_mock.fail_get_transport(times=10)
        response = client.post("/api/scoring/repeater", json=request_data)
        assert response.status_code == status.HTTP_502_BAD_GATEWAY
