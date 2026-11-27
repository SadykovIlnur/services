from decimal import Decimal
from unittest.mock import AsyncMock

from aiokafka.errors import KafkaError
import pytest
from fastapi import status
from fastapi.testclient import TestClient

from app.constants import (
    ACCEPTED,
    ANTIFRAUD_REJECTED,
    CONSUMER_LOAN,
    FREELANCE,
    FULL_TIME,
    OPEN,
    PIONEER_ACCEPTED,
    QUICK_MONEY,
    MICRO_LOAN,
    REJECTED,
)
from tests.constants import PHONE, PIONEER_URL
from tests.mocks import AntifraudServiceMock, DataServiceMock
from tests.integration.helpers import (
    get_kafka_call,
    make_product as _product,
    make_user_data as _user_data
)


class TestPioneerAccepted:
    """Успешные запросы (ACCEPTED, antifraud = passed по умолчанию)."""

    def test_accepted_with_high_score(self, client: TestClient) -> None:
        """Максимальное кол-во баллов. Выбирается лучший продукт."""
        request_data = {
            "user_data": _user_data(),
            "products": [
                _product(MICRO_LOAN),
                _product(QUICK_MONEY),
                _product(CONSUMER_LOAN),
            ],
        }

        response = client.post(PIONEER_URL, json=request_data)
        response_data = response.json()

        assert response.status_code == status.HTTP_200_OK
        assert response_data["decision"] == ACCEPTED
        assert response_data["product"]["name"] == CONSUMER_LOAN

    def test_accepted_with_average_score(self, client: TestClient) -> None:
        """7 баллов. Выбирается средний продукт."""
        request_data = {
            "user_data": _user_data(age=25, monthly_income=10_000),
            "products": [
                _product(MICRO_LOAN),
                _product(QUICK_MONEY),
                _product(CONSUMER_LOAN),
            ],
        }

        response = client.post(PIONEER_URL, json=request_data)
        response_data = response.json()

        assert response.status_code == status.HTTP_200_OK
        assert response_data["decision"] == ACCEPTED
        assert response_data["product"]["name"] == QUICK_MONEY

    def test_accepted_with_low_score(self, client: TestClient) -> None:
        """6 баллов. Выбирается худший продукт."""
        request_data = {
            "user_data": _user_data(
                age=25,
                monthly_income=30_000,
                employment_type=FREELANCE,
                has_property=True,
            ),
            "products": [
                _product(MICRO_LOAN),
                _product(QUICK_MONEY),
                _product(CONSUMER_LOAN),
            ],
        }

        response = client.post(PIONEER_URL, json=request_data)
        response_data = response.json()

        assert response.status_code == status.HTTP_200_OK
        assert response_data["decision"] == ACCEPTED
        assert response_data["product"]["name"] == MICRO_LOAN

    def test_response_returns_request_data(self, client: TestClient) -> None:
        """Поля продукта в ответе и запросе совпадают."""
        credit_product = _product(
            MICRO_LOAN,
            max_amount=111_111,
            term_days=11,
            interest_rate_daily="1.5",
        )
        request_data = {
            "user_data": _user_data(),
            "products": [credit_product],
        }

        response = client.post(PIONEER_URL, json=request_data)
        response_data = response.json()

        assert response.status_code == status.HTTP_200_OK
        assert response_data["decision"] == ACCEPTED
        assert response_data["product"]["name"] == MICRO_LOAN
        assert response_data["product"]["max_amount"] == 111_111
        assert response_data["product"]["term_days"] == 11
        assert Decimal(
            str(response_data["product"]["interest_rate_daily"])
        ) == Decimal("1.5")


class TestPioneerRejected:
    """Успешные запросы (REJECTED)."""

    def test_rejected_when_antifraud_rejected(
        self,
        client: TestClient,
        antifraud_service_mock: AntifraudServiceMock,
    ) -> None:
        """Antifraud вернул rejected, скоринг не проводится."""
        antifraud_service_mock.set_decision(PHONE, ANTIFRAUD_REJECTED)
        request_data = {
            "user_data": _user_data(),
            "products": [
                _product(MICRO_LOAN),
                _product(QUICK_MONEY),
                _product(CONSUMER_LOAN),
            ],
        }

        response = client.post(PIONEER_URL, json=request_data)

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"decision": REJECTED, "product": None}

    def test_rejected_not_enough_score(self, client: TestClient) -> None:
        """Менее 4 баллов. Нет доступных продуктов."""
        request_data = {
            "user_data": _user_data(
                age=25,
                monthly_income=30_000,
                employment_type=FREELANCE,
                has_property=False,
            ),
            "products": [
                _product(MICRO_LOAN),
                _product(QUICK_MONEY),
                _product(CONSUMER_LOAN),
            ],
        }

        response = client.post(PIONEER_URL, json=request_data)

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"decision": REJECTED, "product": None}

    def test_rejected_when_products_list_is_empty(
        self, client: TestClient
    ) -> None:
        """Пустой список кредитных продуктов."""
        request_data = {"user_data": _user_data(), "products": []}

        response = client.post(PIONEER_URL, json=request_data)

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"decision": REJECTED, "product": None}

    def test_rejected_when_products_have_unknown_names(
        self, client: TestClient
    ) -> None:
        """Передан неправильный список кредитных продуктов."""
        request_data = {
            "user_data": _user_data(),
            "products": [_product("qwerty"), _product("ConsumerLaon")],
        }

        response = client.post(PIONEER_URL, json=request_data)

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"decision": REJECTED, "product": None}


class TestPioneerValidation:
    """Провальная валидация (ошибка 422)."""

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
    def test_invalid_phone_validation_error(
        self, client: TestClient, phone: str
    ) -> None:
        """Неправильно указан номер телефона."""
        request_data = {
            "user_data": _user_data(phone=phone),
            "products": [_product(MICRO_LOAN)],
        }

        response = client.post(PIONEER_URL, json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    @pytest.mark.parametrize(
        "age",
        [
            pytest.param(-5, id="below_zero"),
            pytest.param(121, id="above_max_age"),
        ],
    )
    def test_invalid_age(self, client: TestClient, age: int) -> None:
        """Неправильно указан возраст."""
        request_data = {
            "user_data": _user_data(age=age),
            "products": [_product(MICRO_LOAN)],
        }

        response = client.post(PIONEER_URL, json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_invalid_monthly_income(self, client: TestClient) -> None:
        """Неправильно указан доход."""
        request_data = {
            "user_data": _user_data(monthly_income=-10_000),
            "products": [_product(MICRO_LOAN)],
        }

        response = client.post(PIONEER_URL, json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_invalid_employment_type(self, client: TestClient) -> None:
        """Неправильно указан тип занятости."""
        request_data = {
            "user_data": _user_data(employment_type="полная занятость"),
            "products": [_product(MICRO_LOAN)],
        }

        response = client.post(PIONEER_URL, json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_empty_response_data(self, client: TestClient) -> None:
        """Пустой запрос."""
        response = client.post(PIONEER_URL, json={})

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_missing_products(self, client: TestClient) -> None:
        """В запросе отсутствует поле products."""
        request_data = {"user_data": _user_data()}

        response = client.post(PIONEER_URL, json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_invalid_product_field(self, client: TestClient) -> None:
        """В запросе невалидное поле interest_rate_daily в products."""
        credit_product = _product(MICRO_LOAN)
        credit_product["interest_rate_daily"] = "not decimal"
        request_data = {
            "user_data": _user_data(),
            "products": [credit_product],
        }

        response = client.post(PIONEER_URL, json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_missing_user_data(self, client: TestClient) -> None:
        """В запросе отсутствует поле user_data."""
        request_data = {"products": [_product(MICRO_LOAN)]}

        response = client.post(PIONEER_URL, json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_extra_field_in_user_data(self, client: TestClient) -> None:
        """В запросе передано дополнительное поле в user_data."""
        credit_client = _user_data()
        credit_client["extra_field"] = "value"
        request_data = {
            "user_data": credit_client,
            "products": [_product(MICRO_LOAN)]
        }

        response = client.post(PIONEER_URL, json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


class TestPioneerKafkaPublishing:
    """Публикация события pioneer_accepted в Kafka."""

    def test_accepted_publishes_pioneer_accepted(
        self,
        client: TestClient,
        kafka_producer_mock: AsyncMock,
    ) -> None:
        """При accepted отправляется event pioneer_accepted."""
        request_data = {
            "user_data": _user_data(phone=PHONE),
            "products": [_product(MICRO_LOAN, max_amount=30_000, term_days=30)],
        }

        response = client.post(PIONEER_URL, json=request_data)
        call = get_kafka_call(kafka_producer_mock)
        message = call["message"]
        history_entry = message["history_entry"]
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["decision"] == ACCEPTED
        assert call["key"] == PHONE
        assert message["version"] == 1
        assert message["phone"] == PHONE
        assert message["event"] == PIONEER_ACCEPTED
        assert message["profile"] == {
            "age": 28,
            "monthly_income": 45_000,
            "employment_type": FULL_TIME,
            "has_property": True,
        }
        assert history_entry["product_name"] == MICRO_LOAN
        assert history_entry["amount"] == 30_000
        assert history_entry["term_days"] == 30
        assert history_entry["status"] == OPEN
        assert history_entry["close_date"] is None
        assert history_entry["loan_id"].startswith(f"loan_{PHONE}_")

    def test_rejected_does_not_publish(
            self,
            client: TestClient,
            kafka_producer_mock: AsyncMock,
            ) -> None:
        """При rejected сообщение в Kafka не отправляется."""
        request_data = {
            "user_data": _user_data(
                age=25,
                monthly_income=15_000,
                employment_type=FREELANCE,
                has_property=False,
            ),
            "products": [_product(MICRO_LOAN)],
        }

        response = client.post(PIONEER_URL, json=request_data)

        assert response.status_code == status.HTTP_200_OK
        assert response.json()["decision"] == REJECTED
        assert kafka_producer_mock.send_and_wait.called is False

    def test_pioneer_does_not_call_get(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """pioneer не делает GET-запросов."""
        request_data = {
            "user_data": _user_data(),
            "products": [_product(MICRO_LOAN)],
        }
        client.post(PIONEER_URL, json=request_data)
        assert data_service_mock.get_calls == []

    def test_accepted_returns_200_when_kafka_fails(
        self,
        client: TestClient,
        kafka_producer_mock: AsyncMock,
    ) -> None:
        """При ошибке отправки в Kafka: возвращать клиенту 200 OK."""
        request_data = {
            "user_data": _user_data(),
            "products": [_product(MICRO_LOAN)],
        }
        kafka_producer_mock.send_and_wait.side_effect = KafkaError(
            "KafkaError"
        )
        response = client.post(PIONEER_URL, json=request_data)
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["decision"] == ACCEPTED


class TestPioneerAntifraud:
    """Интеграция с antifraud-service."""

    def test_antifraud_called_with_user_data(
        self,
        client: TestClient,
        antifraud_service_mock: AntifraudServiceMock,
    ) -> None:
        """Antifraud вызывается с user_data."""
        request_data = {
            "user_data": _user_data(),
            "products": [_product(MICRO_LOAN)],
        }

        client.post(PIONEER_URL, json=request_data)
        call = antifraud_service_mock.pioneer_calls[0]

        assert len(antifraud_service_mock.pioneer_calls) == 1
        assert call["phone"] == PHONE
        assert call["user_data"]["age"] == 28
        assert call["user_data"]["monthly_income"] == 45_000

    def test_antifraud_rejected_does_not_send_kafka_message(
        self,
        client: TestClient,
        antifraud_service_mock: AntifraudServiceMock,
        kafka_producer_mock: AsyncMock,
    ) -> None:
        """При rejected от antifraud сообщение в Kafka не уходит."""
        antifraud_service_mock.set_decision(PHONE, ANTIFRAUD_REJECTED)
        request_data = {
            "user_data": _user_data(),
            "products": [_product(MICRO_LOAN)],
        }

        response = client.post(PIONEER_URL, json=request_data)

        assert response.json()["decision"] == REJECTED
        assert kafka_producer_mock.send_and_wait.called is False

    def test_antifraud_not_called_on_validation_error(
        self,
        client: TestClient,
        antifraud_service_mock: AntifraudServiceMock,
    ) -> None:
        """При ошибке 422 antifraud-service не вызывается."""
        response = client.post(PIONEER_URL, json={})

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
        assert antifraud_service_mock.pioneer_calls == []

    def test_error_502_when_antifraud_fails(
        self,
        client: TestClient,
        antifraud_service_mock: AntifraudServiceMock,
    ) -> None:
        """Antifraud-service после всех ретраев отдаёт 502."""
        antifraud_service_mock.fail(times=10)
        request_data = {
            "user_data": _user_data(),
            "products": [_product(MICRO_LOAN)],
        }

        response = client.post(PIONEER_URL, json=request_data)

        assert response.status_code == status.HTTP_502_BAD_GATEWAY

    def test_error_500_then_succeeds(
        self,
        client: TestClient,
        antifraud_service_mock: AntifraudServiceMock,
    ) -> None:
        """Ошибка 500 на antifraud-service, ретрай, успех."""
        antifraud_service_mock.fail(times=1)
        request_data = {
            "user_data": _user_data(),
            "products": [_product(MICRO_LOAN)],
        }

        response = client.post(PIONEER_URL, json=request_data)

        assert response.status_code == status.HTTP_200_OK
        assert response.json()["decision"] == ACCEPTED
        assert len(antifraud_service_mock.pioneer_calls) == 2

    def test_stops_after_max_attempts(
        self,
        client: TestClient,
        antifraud_service_mock: AntifraudServiceMock,
    ) -> None:
        """Количество попыток = max_attempts."""
        antifraud_service_mock.fail(times=10)
        request_data = {
            "user_data": _user_data(),
            "products": [_product(MICRO_LOAN)],
        }

        client.post(PIONEER_URL, json=request_data)

        assert len(antifraud_service_mock.pioneer_calls) == 2

    def test_error_502_when_transport_error(
        self,
        client: TestClient,
        antifraud_service_mock: AntifraudServiceMock,
    ) -> None:
        """ConnectTimeout после всех ретраев, ошибка 502."""
        antifraud_service_mock.fail_transport(times=10)
        request_data = {
            "user_data": _user_data(),
            "products": [_product(MICRO_LOAN)],
        }

        response = client.post(PIONEER_URL, json=request_data)

        assert response.status_code == status.HTTP_502_BAD_GATEWAY
