from decimal import Decimal
from unittest.mock import AsyncMock

import pytest
from fastapi import status
from fastapi.testclient import TestClient

from app.constants import (
    ACCEPTED,
    ADVANTAGE_PLUS,
    ANTIFRAUD_REJECTED,
    FREELANCE,
    FULL_TIME,
    LOYALTY_LOAN,
    OPEN,
    PRIME_CREDIT,
    REJECTED,
    REPEATER_ACCEPTED,
)
from tests.mocks import AntifraudServiceMock, DataServiceMock
from tests.integration.helpers import (
    get_kafka_call,
    make_product as _product,
    make_user_data as _user_data,
)
from tests.constants import PHONE, REPEATER_URL


class TestRepeaterAccepted:
    """Успешные запросы (ACCEPTED)."""

    def test_accepted_with_best_product(self, client: TestClient) -> None:
        """
        Максимальное кол-во баллов. Выбирается лучший продукт (79111111111).
        """
        request_data = {
            "user_data": _user_data(
                phone="79111111111", age=30, monthly_income=80_000
            ),
            "products": [
                _product(LOYALTY_LOAN),
                _product(ADVANTAGE_PLUS),
                _product(PRIME_CREDIT),
            ],
        }

        response = client.post(REPEATER_URL, json=request_data)
        response_data = response.json()

        assert response.status_code == status.HTTP_200_OK
        assert response_data["decision"] == ACCEPTED
        assert response_data["product"]["name"] == PRIME_CREDIT

    def test_accepted_with_average_product(self, client: TestClient) -> None:
        """8 баллов. Выбирается средний продукт.(79111111112)."""
        request_data = {
            "user_data": _user_data(
                phone="79111111112", age=25, monthly_income=15_000
            ),
            "products": [
                _product(LOYALTY_LOAN),
                _product(ADVANTAGE_PLUS),
                _product(PRIME_CREDIT),
            ],
        }

        response = client.post(REPEATER_URL, json=request_data)
        response_data = response.json()

        assert response.status_code == status.HTTP_200_OK
        assert response_data["decision"] == ACCEPTED
        assert response_data["product"]["name"] == ADVANTAGE_PLUS

    def test_accepted_with_low_product(self, client: TestClient) -> None:
        """7 баллов. Выбирается худший продукт. (79111111113)."""
        request_data = {
            "user_data": _user_data(
                phone="79111111113",
                age=30,
                monthly_income=35_000,
                employment_type=FREELANCE,
                has_property=False,
            ),
            "products": [
                _product(LOYALTY_LOAN),
                _product(ADVANTAGE_PLUS),
                _product(PRIME_CREDIT),
            ],
        }

        response = client.post(REPEATER_URL, json=request_data)
        response_data = response.json()

        assert response.status_code == status.HTTP_200_OK
        assert response_data["decision"] == ACCEPTED
        assert response_data["product"]["name"] == LOYALTY_LOAN

    def test_accepted_with_open_credit(self, client: TestClient) -> None:
        request_data = {
            "user_data": _user_data(
                phone="79111111131", age=35, monthly_income=60_000
            ),
            "products": [
                _product(LOYALTY_LOAN),
                _product(ADVANTAGE_PLUS),
                _product(PRIME_CREDIT),
            ],
        }

        response = client.post(REPEATER_URL, json=request_data)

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
            "user_data": _user_data(
                phone="79111111111", age=30, monthly_income=80_000
            ),
            "products": [credit_product],
        }

        response = client.post(REPEATER_URL, json=request_data)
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

    def test_rejected_when_antifraud_rejected(
        self,
        client: TestClient,
        antifraud_service_mock: AntifraudServiceMock,
    ) -> None:
        """Antifraud вернул rejected, скоринг не проводится."""
        antifraud_service_mock.set_decision(PHONE, ANTIFRAUD_REJECTED)
        request_data = {
            "user_data": _user_data(
                phone="79111111114",
                age=25,
                monthly_income=15_000,
                employment_type=FREELANCE,
                has_property=False,
            ),
            "products": [_product(LOYALTY_LOAN)],
        }

        response = client.post(REPEATER_URL, json=request_data)

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"decision": REJECTED, "product": None}

    def test_rejected_when_not_enough_score(self, client: TestClient) -> None:
        """Менее 6 баллов. Нет доступных продуктов. (79111111116)"""
        request_data = {
            "user_data": _user_data(
                phone="79111111116",
                age=20,
                monthly_income=15_000,
                employment_type=FREELANCE,
                has_property=False,
            ),
            "products": [_product(LOYALTY_LOAN)],
        }

        response = client.post(REPEATER_URL, json=request_data)

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"decision": REJECTED, "product": None}

    def test_rejected_when_products_empty(self, client: TestClient) -> None:
        """Пустой список кредитных продуктов."""
        request_data = {
            "user_data": _user_data(
                phone="79111111111", age=30, monthly_income=80_000
            ),
            "products": [],
        }

        response = client.post(REPEATER_URL, json=request_data)

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"decision": REJECTED, "product": None}

    def test_rejected_when_products_have_wrong_names(
        self, client: TestClient
    ) -> None:
        """Передан неправильный список кредитных продуктов."""
        request_data = {
            "user_data": _user_data(
                phone="79111111111", age=30, monthly_income=80_000
            ),
            "products": [_product("qwerty"), _product("ConsumerLaon")],
        }

        response = client.post(REPEATER_URL, json=request_data)

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"decision": REJECTED, "product": None}


class TestRepeaterValidation:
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
    def test_invalid_phone(self, client: TestClient, phone: str) -> None:
        """Неправильно указан номер телефона."""
        request_data = {
            "user_data": _user_data(phone=phone),
            "products": [_product(LOYALTY_LOAN)],
        }

        response = client.post(REPEATER_URL, json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_missing_user_data(self, client: TestClient) -> None:
        """В запросе отсутствует поле user_data."""
        request_data = {"products": [_product(LOYALTY_LOAN)]}

        response = client.post(REPEATER_URL, json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_missing_phone_in_user_data(self, client: TestClient) -> None:
        """В запросе отсутствует поле phone в user_data ."""
        user_data = _user_data()
        del user_data["phone"]
        request_data = {
            "user_data": user_data,
            "products": [_product(LOYALTY_LOAN)],
        }

        response = client.post(REPEATER_URL, json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_missing_products_data(self, client: TestClient) -> None:
        """В запросе отсутствует поле products."""
        request_data = {
            "user_data": _user_data(
                phone="79111111111", age=30, monthly_income=80_000
            ),
        }

        response = client.post(REPEATER_URL, json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_extra_field(self, client: TestClient) -> None:
        """В запросе передано дополнительное поле."""
        request_data = {
            "user_data": _user_data(
                phone="79111111111", age=30, monthly_income=80_000
            ),
            "products": [_product(LOYALTY_LOAN)],
            "extra_field": "value",
        }

        response = client.post(REPEATER_URL, json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_invalid_request_product_field(self, client: TestClient) -> None:
        """В запросе невалидное поле interest_rate_daily в products."""
        credit_product = _product(LOYALTY_LOAN)
        credit_product["interest_rate_daily"] = "not decimal"
        request_data = {
            "user_data": _user_data(
                phone="79111111111", age=30, monthly_income=80_000
            ),
            "products": [credit_product],
        }

        response = client.post(REPEATER_URL, json=request_data)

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
            "user_data": _user_data(
                phone=phone, age=30, monthly_income=80_000
            ),
            "products": [
                _product(LOYALTY_LOAN, term_days=30, max_amount=30_000)
            ],
        }

        response = client.post(REPEATER_URL, json=request_data)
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
            "user_data": _user_data(
                phone="79111111116",
                age=20,
                monthly_income=15_000,
                employment_type=FREELANCE,
                has_property=False,
            ),
            "products": [_product(LOYALTY_LOAN)],
        }
        response = client.post(REPEATER_URL, json=request_data)
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["decision"] == REJECTED
        assert kafka_producer_mock.send_and_wait.called is False

    def test_repeater_makes_get_before_scoring(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
        antifraud_service_mock: AntifraudServiceMock,
    ) -> None:
        """Перед скорингом получает данные из /user-data."""
        phone = "79111111111"
        request_data = {
            "user_data": _user_data(
                phone=phone, age=30, monthly_income=80_000
            ),
            "products": [_product(LOYALTY_LOAN)],
        }

        client.post(REPEATER_URL, json=request_data)

        assert len(antifraud_service_mock.repeater_calls) == 1
        assert antifraud_service_mock.repeater_calls[0]["phone"] == phone
        assert data_service_mock.get_calls == [phone]


class TestRepeaterDataServiceErrors:
    """Обработка ошибок data-service при GET."""

    def test_returns_404_when_client_none(self, client: TestClient) -> None:
        """Клиента не существует (ошибка 404)."""
        request_data = {
            "user_data": _user_data(phone="70000000000"),
            "products": [_product(LOYALTY_LOAN)],
        }

        response = client.post(REPEATER_URL, json=request_data)

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_returns_502_when_get_fails(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """GET /user-data после всех ретраев отдаёт 502."""
        request_data = {
            "user_data": _user_data(
                phone="79111111111", age=30, monthly_income=80_000
            ),
            "products": [_product(LOYALTY_LOAN)],
        }
        data_service_mock.fail_get(times=10)

        response = client.post(REPEATER_URL, json=request_data)

        assert response.status_code == status.HTTP_502_BAD_GATEWAY

    def test_retries_on_transient_5xx_then_succeeds(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """Ошибка 500 на GET, ретрай, успех."""
        phone = "79111111111"
        request_data = {
            "user_data": _user_data(
                phone=phone, age=30, monthly_income=80_000
            ),
            "products": [_product(LOYALTY_LOAN)],
        }
        data_service_mock.fail_get(times=1)

        response = client.post(REPEATER_URL, json=request_data)

        assert response.status_code == status.HTTP_200_OK
        assert response.json()["decision"] == ACCEPTED
        assert len(data_service_mock.get_calls) == 2

    def test_stops_after_max_attempts(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """Подсчет количества попыток."""
        request_data = {
            "user_data": _user_data(
                phone="79111111111", age=30, monthly_income=80_000
            ),
            "products": [_product(LOYALTY_LOAN)],
        }
        data_service_mock.fail_get(times=10)

        client.post(REPEATER_URL, json=request_data)

        assert len(data_service_mock.get_calls) == 2

    def test_returns_502_when_transport_error(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """ConnectTimeout после всех ретраев отдаёт 502."""
        request_data = {
            "user_data": _user_data(
                phone="79111111111", age=30, monthly_income=80_000
            ),
            "products": [_product(LOYALTY_LOAN)],
        }
        data_service_mock.fail_get_transport(times=10)
        response = client.post(REPEATER_URL, json=request_data)
        assert response.status_code == status.HTTP_502_BAD_GATEWAY


class TestRepeaterAntifraud:
    """Интеграция с antifraud-service."""

    def test_antifraud_called_with_phone_and_profile(
        self,
        client: TestClient,
        antifraud_service_mock: AntifraudServiceMock,
    ) -> None:
        """Antifraud вызывается с phone и current_profile."""
        request_data = {
            "user_data": _user_data(
                phone="79111111111", age=30, monthly_income=80_000
            ),
            "products": [_product(LOYALTY_LOAN)],
        }

        client.post(REPEATER_URL, json=request_data)
        call = antifraud_service_mock.repeater_calls[0]

        assert len(antifraud_service_mock.repeater_calls) == 1
        assert call["phone"] == "79111111111"
        assert call["current_profile"]["age"] == 30
        assert call["current_profile"]["monthly_income"] == 80_000
        assert call["current_profile"]["employment_type"] == FULL_TIME
        assert call["current_profile"]["has_property"] is True

    def test_antifraud_rejected_does_not_call_data_service(
        self,
        client: TestClient,
        antifraud_service_mock: AntifraudServiceMock,
        data_service_mock: DataServiceMock,
    ) -> None:
        """При rejected от antifraud data-service не вызывается."""
        phone = "79111111111"
        antifraud_service_mock.set_decision(phone, ANTIFRAUD_REJECTED)
        request_data = {
            "user_data": _user_data(
                phone=phone, age=30, monthly_income=80_000
            ),
            "products": [_product(LOYALTY_LOAN)],
        }

        response = client.post(REPEATER_URL, json=request_data)

        assert response.json()["decision"] == REJECTED
        assert data_service_mock.get_calls == []

    def test_antifraud_rejected_does_not_send_kafka_message(
        self,
        client: TestClient,
        antifraud_service_mock: AntifraudServiceMock,
        kafka_producer_mock: AsyncMock,
    ) -> None:
        """При rejected от antifraud сообщение в Kafka не уходит."""
        phone = "79111111111"
        antifraud_service_mock.set_decision(phone, ANTIFRAUD_REJECTED)
        request_data = {
            "user_data": _user_data(
                phone=phone, age=30, monthly_income=80_000
            ),
            "products": [_product(LOYALTY_LOAN)],
        }

        response = client.post(REPEATER_URL, json=request_data)

        assert response.json()["decision"] == REJECTED
        assert kafka_producer_mock.send_and_wait.called is False

    def test_antifraud_not_called_on_validation_error(
        self,
        client: TestClient,
        antifraud_service_mock: AntifraudServiceMock,
    ) -> None:
        """При ошибке 422 antifraud-service не вызывается."""
        response = client.post(REPEATER_URL, json={})

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
        assert antifraud_service_mock.repeater_calls == []

    def test_error_502_when_antifraud_fails(
        self,
        client: TestClient,
        antifraud_service_mock: AntifraudServiceMock,
    ) -> None:
        """Antifraud-service после всех ретраев отдаёт 502."""
        antifraud_service_mock.fail(times=10)
        request_data = {
            "user_data": _user_data(
                phone="79111111111", age=30, monthly_income=80_000
            ),
            "products": [_product(LOYALTY_LOAN)],
        }

        response = client.post(REPEATER_URL, json=request_data)

        assert response.status_code == status.HTTP_502_BAD_GATEWAY

    def test_error_500_then_succeeds(
        self,
        client: TestClient,
        antifraud_service_mock: AntifraudServiceMock,
    ) -> None:
        """Ошибка 500 на antifraud-service, ретрай, успех."""
        antifraud_service_mock.fail(times=1)
        request_data = {
            "user_data": _user_data(
                phone="79111111111", age=30, monthly_income=80_000
            ),
            "products": [_product(LOYALTY_LOAN)],
        }

        response = client.post(REPEATER_URL, json=request_data)

        assert response.status_code == status.HTTP_200_OK
        assert response.json()["decision"] == ACCEPTED
        assert len(antifraud_service_mock.repeater_calls) == 2

    def test_stops_after_max_attempts(
        self,
        client: TestClient,
        antifraud_service_mock: AntifraudServiceMock,
    ) -> None:
        """Количество попыток = max_attempts."""
        antifraud_service_mock.fail(times=10)
        request_data = {
            "user_data": _user_data(
                phone="79111111111", age=30, monthly_income=80_000
            ),
            "products": [_product(LOYALTY_LOAN)],
        }

        client.post(REPEATER_URL, json=request_data)

        assert len(antifraud_service_mock.repeater_calls) == 2

    def test_error_502_when_transport_error(
        self,
        client: TestClient,
        antifraud_service_mock: AntifraudServiceMock,
    ) -> None:
        """ConnectTimeout после всех ретраев, ошибка 502."""
        antifraud_service_mock.fail_transport(times=10)
        request_data = {
            "user_data": _user_data(
                phone="79111111111", age=30, monthly_income=80_000
            ),
            "products": [_product(LOYALTY_LOAN)],
        }

        response = client.post(REPEATER_URL, json=request_data)

        assert response.status_code == status.HTTP_502_BAD_GATEWAY
