import pytest
from fastapi import status
from fastapi.testclient import TestClient

from app.constants import PASSED, REJECTED, UNEMPLOYED, RejectionReason
from tests.constants import PIONEER_URL
from tests.helpers import make_user_data
from tests.mocks import DataServiceMock, FakeRedisClient


class TestPioneerPassed:
    """Успешные запросы (PASSED)."""

    def test_passed_with_valid_data(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """Валидный запрос."""
        response = client.post(
            PIONEER_URL, json={"user_data": make_user_data()}
        )

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"decision": PASSED, "reasons": []}
        assert data_service_mock.requests == []

    def test_passed_with_boundary_values(self, client: TestClient) -> None:
        """Граничные валидные значения."""
        user_data = make_user_data(
            age=18, monthly_income=10_000, has_property=False
        )

        response = client.post(PIONEER_URL, json={"user_data": user_data})

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"decision": PASSED, "reasons": []}

    def test_passed_with_three_attempts(self, client: TestClient) -> None:
        """Первые 3 заявки без REJECTED."""
        request_data = {"user_data": make_user_data()}

        for _ in range(3):
            response = client.post(PIONEER_URL, json=request_data)

            assert response.status_code == status.HTTP_200_OK
            assert response.json() == {"decision": PASSED, "reasons": []}


class TestPioneerRejected:
    """Успешные запросы (REJECTED)."""

    def test_rejected_when_age_below_18(self, client: TestClient) -> None:
        """Код B1: Минимальный возраст. Правило: age ≥ MIN_AGE."""
        request_data = {"user_data": make_user_data(age=17)}

        response = client.post(PIONEER_URL, json=request_data)
        response_data = response.json()

        assert response.status_code == status.HTTP_200_OK
        assert response_data["decision"] == REJECTED
        assert (
            response_data["reasons"]
            == [RejectionReason.AGE_BELOW_MINIMUM.value]
        )

    def test_rejected_when_income_below_minimum(
        self, client: TestClient
    ) -> None:
        """
        Код B2: Минимальный доход.
        Правило: monthly_income ≥ MIN_MONTHLY_INCOME.
        """
        request_data = {
            "user_data": make_user_data(
                monthly_income=9_999, has_property=False
            )
        }

        response = client.post(PIONEER_URL, json=request_data)
        response_data = response.json()

        assert response.status_code == status.HTTP_200_OK
        assert response_data["decision"] == REJECTED
        assert response_data["reasons"] == [
            RejectionReason.MONTHLY_INCOME_BELOW_MINIMUM.value
        ]

    def test_rejected_when_unemployed(self, client: TestClient) -> None:
        """Код B3: Статус занятости. Правило: employment_type != unemployed."""
        request_data = {
            "user_data": make_user_data(employment_type=UNEMPLOYED)
        }

        response = client.post(PIONEER_URL, json=request_data)
        response_data = response.json()

        assert response.status_code == status.HTTP_200_OK
        assert response_data["decision"] == REJECTED
        assert (
            response_data["reasons"] == [RejectionReason.UNEMPLOYED_TYPE.value]
        )

    def test_rejected_when_exceed_attempts(self, client: TestClient) -> None:
        """
        Код P1: Лимит заявок за 24 часа.
        Правило: число заявок > MAX_ATTEMPTS_COUNT заявок
        по номеру телефона за последние 24 часа -> отказ.
        """
        request_data = {"user_data": make_user_data()}

        for _ in range(3):
            response = client.post(PIONEER_URL, json=request_data)
            assert response.json()["decision"] == PASSED

        response = client.post(PIONEER_URL, json=request_data)
        response_data = response.json()

        assert response.status_code == status.HTTP_200_OK
        assert response_data["decision"] == REJECTED
        assert response_data["reasons"] == [
            RejectionReason.DAILY_ATTEMPTS_EXCEEDING.value.format(count=4)
        ]

    def test_rejected_when_has_property_with_low_income(
        self, client: TestClient
    ) -> None:
        """
        Код P2: Недвижимость при низком доходе.
        Правило: has_property = true и
        monthly_income < MIN_SUSPICIOUS_INCOME -> отказ.
        """
        request_data = {
            "user_data": make_user_data(
                monthly_income=15_000, has_property=True
            )
        }

        response = client.post(PIONEER_URL, json=request_data)
        response_data = response.json()

        assert response.status_code == status.HTTP_200_OK
        assert response_data["decision"] == REJECTED
        assert response_data["reasons"] == [
            RejectionReason.PROPERTY_WITH_LOW_INCOME.value
        ]

    def test_rejected_with_multiple_reasons(self, client: TestClient) -> None:
        """Несколько причин в порядке проверок."""
        request_data = {
            "user_data": make_user_data(
                age=17,
                monthly_income=5_000,
                employment_type=UNEMPLOYED,
                has_property=True,
            )
        }

        response = client.post(PIONEER_URL, json=request_data)
        response_data = response.json()

        assert response.status_code == status.HTTP_200_OK
        assert response_data["decision"] == REJECTED
        assert response_data["reasons"] == [
            RejectionReason.AGE_BELOW_MINIMUM.value,
            RejectionReason.MONTHLY_INCOME_BELOW_MINIMUM.value,
            RejectionReason.UNEMPLOYED_TYPE.value,
            RejectionReason.PROPERTY_WITH_LOW_INCOME.value,
        ]


class TestPioneerValidation:
    """Провальная валидация (ошибка 422)."""

    @pytest.mark.parametrize(
        "phone",
        [
            pytest.param("7123456789", id="10_digits"),
            pytest.param("712345678910", id="12_digits"),
            pytest.param("99123456789", id="first_digit_not_7"),
            pytest.param("7qwertyuiop", id="non_digits"),
            pytest.param("", id="empty"),
        ],
    )
    def test_invalid_phone_validation_error(
        self, client: TestClient, phone: str
    ) -> None:
        """Неправильно указан номер телефона."""
        request_data = {"user_data": make_user_data(phone=phone)}

        response = client.post(PIONEER_URL, json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    @pytest.mark.parametrize(
        "age",
        [
            pytest.param(-5, id="below_zero"),
            pytest.param(121, id="above_max"),
        ],
    )
    def test_invalid_age(self, client: TestClient, age: int) -> None:
        """Неправильно указан возраст."""
        request_data = {"user_data": make_user_data(age=age)}

        response = client.post(PIONEER_URL, json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_invalid_monthly_income(self, client: TestClient) -> None:
        """Неправильно указан доход."""
        request_data = {"user_data": make_user_data(monthly_income=-10_000)}

        response = client.post(PIONEER_URL, json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_invalid_employment_type(self, client: TestClient) -> None:
        """Неправильно указан тип занятости."""
        request_data = {
            "user_data": make_user_data(employment_type="полная занятость")
        }

        response = client.post(PIONEER_URL, json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_empty_response_data(self, client: TestClient) -> None:
        """Пустой запрос."""
        response = client.post(PIONEER_URL, json={})

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_missing_phone(self, client: TestClient) -> None:
        """В запросе отсутствует поле phone."""
        user_data = make_user_data()
        del user_data["phone"]
        request_data = {"user_data": user_data}

        response = client.post(PIONEER_URL, json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_extra_field_in_user_data(self, client: TestClient) -> None:
        """В запросе передано дополнительное поле в user_data."""
        user_data = make_user_data()
        user_data["extra_field"] = "value"
        request_data = {"user_data": user_data}

        response = client.post(PIONEER_URL, json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_extra_field_in_request(self, client: TestClient) -> None:
        """Лишнее поле в корне запроса."""
        request_data = {"user_data": make_user_data(), "extra_field": "value"}

        response = client.post(PIONEER_URL, json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


def test_error_502_when_redis_unavailable(
    client: TestClient,
    fake_redis_client: FakeRedisClient,
) -> None:
    """Redis недоступен: ошибка 502."""
    fake_redis_client.fail_set = True
    request_data = {"user_data": make_user_data()}

    response = client.post(PIONEER_URL, json=request_data)

    assert response.status_code == status.HTTP_502_BAD_GATEWAY


def test_no_calls_to_data_service(
    client: TestClient,
    data_service_mock: DataServiceMock,
) -> None:
    """Для pioneer не выполняется HTTP-запросов к data-service."""
    client.post(PIONEER_URL, json={"user_data": make_user_data()})

    assert data_service_mock.requests == []
    assert data_service_mock.get_calls == []
