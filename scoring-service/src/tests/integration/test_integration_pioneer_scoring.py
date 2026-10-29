from decimal import Decimal

import pytest
from fastapi import status
from fastapi.testclient import TestClient

from app.constants import (
    ACCEPTED,
    CONSUMER_LOAN,
    FREELANCE,
    FULL_TIME,
    QUICK_MONEY,
    MICRO_LOAN,
    REJECTED,
    UNEMPLOYED
)
from tests.constants import PHONE
from tests.mocks import DataServiceMock
from tests.integration.helpers import (
    make_product as _product,
    make_user_data as _user_data
)


class TestPioneerAccepted:
    """Успешные запросы (ACCEPTED)."""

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

        response = client.post("/api/scoring/pioneer", json=request_data)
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

        response = client.post("/api/scoring/pioneer", json=request_data)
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

        response = client.post("/api/scoring/pioneer", json=request_data)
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

        response = client.post("/api/scoring/pioneer", json=request_data)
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

    def test_rejected_when_age_below_18(self, client: TestClient) -> None:
        """Возраст менее 18 лет."""
        request_data = {
            "user_data": _user_data(age=17),
            "products": [_product(MICRO_LOAN)],
        }

        response = client.post("/api/scoring/pioneer", json=request_data)

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"decision": REJECTED, "product": None}

    def test_rejected_when_income_below_10000(
        self, client: TestClient
    ) -> None:
        """Ежемесячный доход менее 10000."""
        request_data = {
            "user_data": _user_data(monthly_income=9_999),
            "products": [_product(MICRO_LOAN)],
        }

        response = client.post("/api/scoring/pioneer", json=request_data)
        response_data = response.json()

        assert response.status_code == status.HTTP_200_OK
        assert response_data == {"decision": REJECTED, "product": None}

    def test_rejected_when_unemployed(self, client: TestClient) -> None:
        """Статус занятости: безработный."""
        request_data = {
            "user_data": _user_data(employment_type=UNEMPLOYED),
            "products": [_product(MICRO_LOAN)],
        }

        response = client.post("/api/scoring/pioneer", json=request_data)
        response_data = response.json()

        assert response.status_code == status.HTTP_200_OK
        assert response_data == {"decision": REJECTED, "product": None}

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

        response = client.post("/api/scoring/pioneer", json=request_data)

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"decision": REJECTED, "product": None}

    def test_rejected_when_products_list_is_empty(
        self, client: TestClient
    ) -> None:
        """Пустой список кредитных продуктов."""
        request_data = {"user_data": _user_data(), "products": []}

        response = client.post("/api/scoring/pioneer", json=request_data)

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

        response = client.post("/api/scoring/pioneer", json=request_data)

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"decision": REJECTED, "product": None}


class TestPioneerValidation:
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
    def test_invalid_phone_validation_error(
        self, client: TestClient, phone: str
    ) -> None:
        """Неправильно указан номер телефона."""
        request_data = {
            "user_data": _user_data(phone=phone),
            "products": [_product(MICRO_LOAN)],
        }

        response = client.post("/api/scoring/pioneer", json=request_data)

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

        response = client.post("/api/scoring/pioneer", json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_invalid_monthly_income(self, client: TestClient) -> None:
        """Неправильно указан доход."""
        request_data = {
            "user_data": _user_data(monthly_income=-10_000),
            "products": [_product(MICRO_LOAN)],
        }

        response = client.post("/api/scoring/pioneer", json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_invalid_employment_type(self, client: TestClient) -> None:
        """Неправильно указан тип занятости."""
        request_data = {
            "user_data": _user_data(employment_type="полная занятость"),
            "products": [_product(MICRO_LOAN)],
        }

        response = client.post("/api/scoring/pioneer", json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_empty_response_data(self, client: TestClient) -> None:
        """Пустой запрос."""
        response = client.post("/api/scoring/pioneer", json={})

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_missing_products(self, client: TestClient) -> None:
        """В запросе отсутствует поле products."""
        request_data = {"user_data": _user_data()}

        response = client.post("/api/scoring/pioneer", json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_invalid_product_field(self, client: TestClient) -> None:
        """В запросе невалидное поле interest_rate_daily в products."""
        credit_product = _product(MICRO_LOAN)
        credit_product["interest_rate_daily"] = "not decimal"
        request_data = {
            "user_data": _user_data(),
            "products": [credit_product],
        }

        response = client.post("/api/scoring/pioneer", json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_missing_user_data(self, client: TestClient) -> None:
        """В запросе отсутствует поле user_data."""
        request_data = {"products": [_product(MICRO_LOAN)]}

        response = client.post("/api/scoring/pioneer", json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_extra_field_in_user_data(self, client: TestClient) -> None:
        """В запросе передано дополнительное поле в user_data."""
        credit_client = _user_data()
        credit_client["extra_field"] = "value"
        request_data = {
            "user_data": credit_client,
            "products": [_product(MICRO_LOAN)]
        }

        response = client.post("/api/scoring/pioneer", json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


class TestClientProfileStorage:
    """Сохранение профиля."""

    def test_accepted_saves_profile(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """При accepted профиль клиента сохраняется."""
        phone = PHONE
        request_data = {
            "user_data": _user_data(phone=phone),
            "products": [_product(MICRO_LOAN)],
        }

        response = client.post("/api/scoring/pioneer", json=request_data)
        user = data_service_mock.require_user(phone)

        assert response.status_code == status.HTTP_200_OK
        assert response.json()["decision"] == ACCEPTED
        assert user["profile"]["age"] == 28
        assert user["profile"]["monthly_income"] == 45_000
        assert user["profile"]["employment_type"] == FULL_TIME
        assert user["profile"]["has_property"] is True

    def test_rejected_does_not_save_profile(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """При rejected профиль клиента не сохраняется."""
        phone = PHONE
        request_data = {
            "user_data": _user_data(phone=phone, age=17),
            "products": [_product(MICRO_LOAN)],
        }

        response = client.post("/api/scoring/pioneer", json=request_data)

        assert response.status_code == status.HTTP_200_OK
        assert response.json()["decision"] == REJECTED
        assert data_service_mock.get_user(phone) is None
        assert data_service_mock.put_calls == []

    def test_accepted_overwrites_previous_profile(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """Повторный accepted перезаписывает профиль в data-service."""
        phone = PHONE
        first_request_data = {
            "user_data": _user_data(phone=phone, age=30),
            "products": [_product(MICRO_LOAN)],
        }
        second_request_data = {
            "user_data": _user_data(phone=phone, age=40),
            "products": [_product(MICRO_LOAN)],
        }

        client.post(
            "/api/scoring/pioneer", json=first_request_data
        )
        client.post(
            "/api/scoring/pioneer", json=second_request_data
        )
        user = data_service_mock.require_user(phone)

        assert user["profile"]["age"] == 40
        assert len(user["history"]) == 2

    def test_accepted_sends_loan_entry(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """PUT содержит loan_entry c корректным loan_id и статусом open."""
        phone = PHONE
        request_data = {
            "user_data": _user_data(phone=phone),
            "products": [_product(MICRO_LOAN, term_days=11, max_amount=33_000)],
        }

        client.post("/api/scoring/pioneer", json=request_data)
        body = data_service_mock.put_calls[0]
        entry = body["loan_entry"]

        assert len(data_service_mock.put_calls) == 1
        assert body["phone"] == phone
        assert body["profile"]["age"] == 28
        assert entry["product_name"] == MICRO_LOAN
        assert entry["amount"] == 33_000
        assert entry["term_days"] == 11
        assert entry["status"] == "open"
        assert entry.get("close_date") is None 
        assert entry["loan_id"].startswith(f"loan_{phone}_")

    def test_accepted_returns_502_when_data_service_unavailable(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """Если PUT исчерпал ретраи — 502, данные не сохранены."""
        phone = PHONE
        request_data = {
            "user_data": _user_data(phone=phone),
            "products": [_product(MICRO_LOAN)],
        }
        data_service_mock.fail_put(times=10)

        response = client.post(
            "/api/scoring/pioneer", json=request_data
        )

        assert response.status_code == status.HTTP_502_BAD_GATEWAY
        assert data_service_mock.get_user(phone) is None


class TestPioneerDataServiceErrors:
    """Обработка ошибок data-service."""

    def test_returns_502_when_put_fails(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """PUT /user-data после всех ретраев отдаёт 5xx — 502."""
        phone = PHONE
        request_data = {
            "user_data": _user_data(phone=phone),
            "products": [_product(MICRO_LOAN)],
        }
        data_service_mock.fail_put(times=10)

        response = client.post(
            "/api/scoring/pioneer", json=request_data,
        )

        assert response.status_code == status.HTTP_502_BAD_GATEWAY
        assert data_service_mock.get_user(phone) is None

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

        client.post(
            "/api/scoring/pioneer", json=request_data,
        )

        assert data_service_mock.get_calls == []

    def test_retries_on_transient_5xx_then_succeeds(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """Ошибка 500 на PUT, ретрай, успех."""
        phone = PHONE
        request_data = {
            "user_data": _user_data(phone=phone),
            "products": [_product(MICRO_LOAN)],
        }
        data_service_mock.fail_put(times=1)

        response = client.post(
            "/api/scoring/pioneer", json=request_data,
        )

        assert response.status_code == status.HTTP_200_OK
        assert response.json()["decision"] == "accepted"
        assert data_service_mock.get_user(phone) is not None
        assert len(data_service_mock.put_calls) == 2
