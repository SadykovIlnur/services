from decimal import Decimal
from typing import Any

import pytest
from fastapi import status
from fastapi.testclient import TestClient

from app.constants import ACCEPTED, FREELANCE, FULL_TIME, REJECTED, UNEMPLOYED
from app.api.v1.scoring import _credit_client_base


def _user_data(**overrides: Any) -> dict[str, Any]:
    """Формирует словарь с данными клиента для запросов."""
    data = {
        "phone": "79123456789",
        "age": 28,
        "monthly_income": 45_000,
        "employment_type": FULL_TIME,
        "has_property": True,
    }
    data.update(overrides)
    return data


def _product(
    name: str,
    *,
    max_amount: int = 100_000,
    term_days: int = 30,
    interest_rate_daily: float | str = 2.0,
) -> dict[str, Any]:
    """Формирует словарь с описанием кредитного продукта для запросов."""
    return {
        "name": name,
        "max_amount": max_amount,
        "term_days": term_days,
        "interest_rate_daily": interest_rate_daily,
    }


class TestPioneerAccepted:
    """Успешные запросы (ACCEPTED)."""

    def test_accepted_with_high_score(self, client: TestClient) -> None:
        """Максимальное кол-во баллов. Выбирается лучший продукт."""
        request_data = {
            "user_data": _user_data(),
            "products": [
                _product("MicroLoan"),
                _product("QuickMoney"),
                _product("ConsumerLoan"),
            ],
        }
        response = client.post("/api/scoring/pioneer", json=request_data)
        response_data = response.json()
        assert response.status_code == status.HTTP_200_OK
        assert response_data["decision"] == ACCEPTED
        assert response_data["product"]["name"] == "ConsumerLoan"

    def test_accepted_with_average_score(self, client: TestClient) -> None:
        """7 баллов. Выбирается средний продукт."""
        request_data = {
            "user_data": _user_data(age=25, monthly_income=10_000),
            "products": [
                _product("MicroLoan"),
                _product("QuickMoney"),
                _product("ConsumerLoan"),
            ],
        }
        response = client.post("/api/scoring/pioneer", json=request_data)
        response_data = response.json()
        assert response.status_code == status.HTTP_200_OK
        assert response_data["decision"] == ACCEPTED
        assert response_data["product"]["name"] == "QuickMoney"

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
                _product("MicroLoan"),
                _product("QuickMoney"),
                _product("ConsumerLoan"),
            ],
        }
        response = client.post("/api/scoring/pioneer", json=request_data)
        response_data = response.json()
        assert response.status_code == status.HTTP_200_OK
        assert response_data["decision"] == ACCEPTED
        assert response_data["product"]["name"] == "MicroLoan"

    def test_response_returns_request_data(self, client: TestClient) -> None:
        """Поля продукта в ответе и запросе совпадают."""
        credit_product = _product(
            "MicroLoan",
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
        product_response_data = response_data["product"]
        assert response.status_code == status.HTTP_200_OK
        assert response_data["decision"] == ACCEPTED
        assert product_response_data["name"] == "MicroLoan"
        assert product_response_data["max_amount"] == 111_111
        assert product_response_data["term_days"] == 11
        assert Decimal(
            str(product_response_data["interest_rate_daily"])
        ) == Decimal("1.5")


class TestPioneerRejected:
    """Успешные запросы (REJECTED)."""

    def test_rejected_when_age_below_18(self, client: TestClient) -> None:
        """Возраст менее 18 лет."""
        request_data = {
            "user_data": _user_data(age=17),
            "products": [_product("MicroLoan")],
        }
        response = client.post("/api/scoring/pioneer", json=request_data)
        response_data = response.json()
        assert response.status_code == status.HTTP_200_OK
        assert response_data == {"decision": REJECTED, "product": None}

    def test_rejected_when_income_below_10000(
        self, client: TestClient
    ) -> None:
        """Ежемесячный доход менее 10000."""
        request_data = {
            "user_data": _user_data(monthly_income=9_999),
            "products": [_product("MicroLoan")],
        }
        response = client.post("/api/scoring/pioneer", json=request_data)
        response_data = response.json()
        assert response.status_code == status.HTTP_200_OK
        assert response_data == {"decision": REJECTED, "product": None}

    def test_rejected_when_unemployed(self, client: TestClient) -> None:
        """Статус занятости: безработный."""
        request_data = {
            "user_data": _user_data(employment_type=UNEMPLOYED),
            "products": [_product("MicroLoan")],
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
                _product("MicroLoan"),
                _product("QuickMoney"),
                _product("ConsumerLoan"),
            ],
        }
        response = client.post("/api/scoring/pioneer", json=request_data)
        response_data = response.json()
        assert response.status_code == status.HTTP_200_OK
        assert response_data == {"decision": REJECTED, "product": None}

    def test_rejected_when_products_list_is_empty(
        self, client: TestClient
    ) -> None:
        """Пустой список кредитных продуктов."""
        request_data = {"user_data": _user_data(), "products": []}
        response = client.post("/api/scoring/pioneer", json=request_data)
        response_data = response.json()
        assert response.status_code == status.HTTP_200_OK
        assert response_data == {"decision": REJECTED, "product": None}

    def test_rejected_when_products_have_unknown_names(
        self, client: TestClient
    ) -> None:
        """Передан неправильный список кредитных продуктов."""
        request_data = {
            "user_data": _user_data(),
            "products": [_product("qwerty"), _product("ConsumerLaon")],
        }
        response = client.post("/api/scoring/pioneer", json=request_data)
        response_data = response.json()
        assert response.status_code == status.HTTP_200_OK
        assert response_data == {"decision": REJECTED, "product": None}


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
            "products": [_product("MicroLoan")],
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
            "products": [_product("MicroLoan")],
        }
        response = client.post("/api/scoring/pioneer", json=request_data)
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_invalid_monthly_income(self, client: TestClient) -> None:
        """Неправильно указан доход."""
        request_data = {
            "user_data": _user_data(monthly_income=-10_000),
            "products": [_product("MicroLoan")],
        }
        response = client.post("/api/scoring/pioneer", json=request_data)
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_invalid_employment_type(self, client: TestClient) -> None:
        """Неправильно указан тип занятости."""
        request_data = {
            "user_data": _user_data(employment_type="полная занятость"),
            "products": [_product("MicroLoan")],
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
        credit_product = _product("MicroLoan")
        credit_product["interest_rate_daily"] = "not decimal"
        request_data = {
            "user_data": _user_data(),
            "products": [credit_product],
        }
        response = client.post("/api/scoring/pioneer", json=request_data)
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_missing_user_data(self, client: TestClient) -> None:
        """В запросе отсутствует поле user_data."""
        request_data = {"products": [_product("MicroLoan")]}
        response = client.post("/api/scoring/pioneer", json=request_data)
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_extra_field_in_user_data(self, client: TestClient) -> None:
        """В запросе передано дополнительное поле в user_data."""
        credit_client = _user_data()
        credit_client["extra_field"] = "value"
        request_data = {
            "user_data": credit_client,
            "products": [_product("MicroLoan")]
        }
        response = client.post("/api/scoring/pioneer", json=request_data)
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


class TestClientProfileStorage:
    """Сохранение профиля."""

    def test_accepted_saves_profile(self, client: TestClient) -> None:
        """При accepted профиль клиента сохраняется."""
        phone = "79123456789"
        storage = _credit_client_base
        request_data = {
            "user_data": _user_data(phone=phone),
            "products": [_product("MicroLoan")],
        }
        response = client.post("/api/scoring/pioneer", json=request_data)
        assert response.json()["decision"] == ACCEPTED
        assert phone in storage
        assert storage[phone].phone == phone

    def test_rejected_does_not_save_profile(self, client: TestClient) -> None:
        """При rejected профиль клиента не сохраняется."""
        phone = "79123456789"
        request_data = {
            "user_data": _user_data(phone=phone, age=17),
            "products": [_product("MicroLoan")],
        }
        response = client.post("/api/scoring/pioneer", json=request_data)
        assert response.json()["decision"] == REJECTED
        assert phone not in _credit_client_base

    def test_accepted_overwrites_previous_profile(
        self, client: TestClient
    ) -> None:
        """Повторный accepted перезаписывает профиль."""
        phone = "79123456789"
        first_request_data = {
            "user_data": _user_data(phone=phone, age=30),
            "products": [_product("MicroLoan")],
        }
        second_request_data = {
            "user_data": _user_data(phone=phone, age=40),
            "products": [_product("MicroLoan")],
        }
        assert (
            client.post(
                "/api/scoring/pioneer", json=first_request_data
            ).json()["decision"] == ACCEPTED
        )
        assert (
            client.post(
                "/api/scoring/pioneer", json=second_request_data
            ).json()["decision"] == ACCEPTED
        )
        assert _credit_client_base[phone].age == 40

    def test_different_profiles_are_saved(self, client: TestClient) -> None:
        """Профили разных клиентов успешно сохраняются."""
        phones = ["79123456789", "71123456789"]
        storage = _credit_client_base
        for phone in phones:
            request_data = {
                "user_data": _user_data(phone=phone),
                "products": [_product("MicroLoan")],
            }
            response = client.post("/api/scoring/pioneer", json=request_data)
            assert response.json()["decision"] == ACCEPTED
        for phone in phones:
            assert phone in _credit_client_base
            assert storage[phone].phone == phone

    def test_saved_data_matches_request_data(self, client: TestClient) -> None:
        """В хранилище лежат теже данные клиента, что были в запросе."""
        phone = "79123456789"
        user = _user_data(
            phone=phone,
            age=28,
            monthly_income=45_000,
            employment_type=FULL_TIME,
            has_property=True,
        )
        response = client.post(
            "/api/scoring/pioneer",
            json={"user_data": user, "products": [_product("MicroLoan")]}
        )
        saved_data = _credit_client_base[phone]
        assert response.status_code == status.HTTP_200_OK
        assert saved_data.phone == phone
        assert saved_data.age == 28
        assert saved_data.monthly_income == 45_000
        assert saved_data.employment_type == FULL_TIME
        assert saved_data.has_property is True
