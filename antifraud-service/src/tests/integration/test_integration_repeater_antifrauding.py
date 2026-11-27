from datetime import timedelta

import pytest
from fastapi import status
from fastapi.testclient import TestClient

from app.constants import (
    CLOSED,
    FREELANCE,
    FULL_TIME,
    OPEN,
    PASSED,
    REJECTED,
    UNEMPLOYED,
    USER_DATA_ENDPOINT,
    RejectionReason
)
from tests.constants import PHONE, REPEATER_URL
from tests.helpers import make_profile, today as _today
from tests.integration.helpers import make_loan
from tests.mocks import DataServiceMock


class TestRepeaterPassed:
    """Успешные запросы (PASSED)."""

    def test_passed_with_valid_data(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """Валидный запрос."""
        data_service_mock.seed(PHONE, profile=make_profile(), history=[])
        request_data = {"phone": PHONE, "current_profile": make_profile()}

        response = client.post(REPEATER_URL, json=request_data)
        request = data_service_mock.requests[0]

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"decision": PASSED, "reasons": []}
        assert len(data_service_mock.requests) == 1
        assert request.method == "GET"
        assert request.url.path == USER_DATA_ENDPOINT
        assert request.url.params.get("phone") == PHONE
        assert data_service_mock.get_calls == [PHONE]

    def test_passed_with_boundary_values(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """Граничные валидные значения."""
        user_data = make_profile(
            age=18, monthly_income=10_000, has_property=False
        )
        data_service_mock.seed(PHONE, profile=user_data, history=[])
        request_data = {"phone": PHONE, "current_profile": user_data}

        response = client.post(REPEATER_URL, json=request_data)
        request = data_service_mock.requests[0]

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"decision": PASSED, "reasons": []}
        assert len(data_service_mock.requests) == 1
        assert request.method == "GET"
        assert request.url.path == USER_DATA_ENDPOINT
        assert request.url.params.get("phone") == PHONE
        assert data_service_mock.get_calls == [PHONE]

    def test_passed_with_old_loan(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """Код R2 не срабатывает, если последний займ старше 30 дней."""
        today = _today()
        old_loan = make_loan(
            PHONE,
            issue_date=today - timedelta(days=60),
            term_days=30,
            status=CLOSED,
            close_date=today - timedelta(days=35),
        )
        data_service_mock.seed(
            PHONE,
            profile=make_profile(monthly_income=20_000),
            history=[old_loan],
        )
        request_data = {
            "phone": PHONE,
            "current_profile": make_profile(monthly_income=50_000),
        }

        response = client.post(REPEATER_URL, json=request_data)

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"decision": PASSED, "reasons": []}


class TestRepeaterRejected:
    """Успешные запросы (REJECTED)."""

    def test_rejected_when_age_below_18(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """Код B1: Минимальный возраст. Правило: age ≥ MIN_AGE."""
        data_service_mock.seed(PHONE, profile=make_profile(), history=[])
        request_data = {
            "phone": PHONE,
            "current_profile": make_profile(age=17),
        }

        response = client.post(REPEATER_URL, json=request_data)
        response_data = response.json()

        assert response.status_code == status.HTTP_200_OK
        assert response_data["decision"] == REJECTED
        assert (
            response_data["reasons"]
            == [RejectionReason.AGE_BELOW_MINIMUM.value]
        )

    def test_rejected_when_income_below_minimum(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """
        Код B2: Минимальный доход.
        Правило: monthly_income ≥ MIN_MONTHLY_INCOME.
        """
        data_service_mock.seed(PHONE, profile=make_profile(), history=[])
        request_data = {
            "phone": PHONE,
            "current_profile": make_profile(monthly_income=9_999),
        }

        response = client.post(REPEATER_URL, json=request_data)
        response_data = response.json()

        assert response.status_code == status.HTTP_200_OK
        assert response_data["decision"] == REJECTED
        assert response_data["reasons"] == [
            RejectionReason.MONTHLY_INCOME_BELOW_MINIMUM.value
        ]

    def test_rejected_when_unemployed(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """Код B3: Статус занятости. Правило: employment_type != unemployed."""
        data_service_mock.seed(PHONE, profile=make_profile(), history=[])
        request_data = {
            "phone": PHONE,
            "current_profile": make_profile(employment_type=UNEMPLOYED),
        }

        response = client.post(REPEATER_URL, json=request_data)
        response_data = response.json()

        assert response.status_code == status.HTTP_200_OK
        assert response_data["decision"] == REJECTED
        assert (
            response_data["reasons"]
            == [RejectionReason.UNEMPLOYED_TYPE.value]
        )

    def test_rejected_when_open_loan_overdue(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """
        Код R1: Просроченные платежи.
        Правило: Если в кредитной истории есть
        хотя бы один просроченный займ -> отказ.
        открытый просроченный заём
        """
        today = _today()
        overdue_loan = make_loan(
            PHONE,
            issue_date=today - timedelta(days=100),
            term_days=30,
            status=OPEN,
            close_date=None,
        )
        data_service_mock.seed(
            PHONE,
            profile=make_profile(),
            history=[overdue_loan]
        )
        request_data = {"phone": PHONE, "current_profile": make_profile()}

        response = client.post(REPEATER_URL, json=request_data)
        response_data = response.json()

        assert response.status_code == status.HTTP_200_OK
        assert response_data["decision"] == REJECTED
        assert response_data["reasons"] == [RejectionReason.OVERDUE_LOAN.value]

    def test_rejected_when_closed_loan_overdue(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """
        Код R1: Просроченные платежи.
        Правило: Если в кредитной истории есть
        хотя бы один просроченный займ -> отказ.
        закрытый просроченный заём
        """
        today = _today()
        overdue_loan = make_loan(
            PHONE,
            issue_date=today - timedelta(days=100),
            term_days=30,
            status=CLOSED,
            close_date=today - timedelta(days=40),
        )
        data_service_mock.seed(
            PHONE,
            profile=make_profile(),
            history=[overdue_loan]
        )
        request_data = {"phone": PHONE, "current_profile": make_profile()}

        response = client.post(REPEATER_URL, json=request_data)
        response_data = response.json()

        assert response.status_code == status.HTTP_200_OK
        assert response_data["decision"] == REJECTED
        assert response_data["reasons"] == [RejectionReason.OVERDUE_LOAN.value]

    def test_rejected_when_income_increases_rapid(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """
        Код R2.1: Резкое изменение данных профиля.
        Правило: Текущий доход ≥ INCOME_GROWTH_MULTIPLIER * прошлый -> отказ.
        """
        today = _today()
        last_loan = make_loan(
            PHONE,
            issue_date=today - timedelta(days=10),
            term_days=30,
            status=OPEN,
            close_date=None,
        )
        data_service_mock.seed(
            PHONE,
            profile=make_profile(monthly_income=20_000),
            history=[last_loan],
        )
        request_data = {
            "phone": PHONE,
            "current_profile": make_profile(monthly_income=50_000),
        }

        response = client.post(REPEATER_URL, json=request_data)
        response_data = response.json()

        assert response.status_code == status.HTTP_200_OK
        assert response_data["decision"] == REJECTED
        assert response_data["reasons"] == [
            RejectionReason.SUSPICIOUS_INCOME_INCREASING.value.format(
                percent=150.0
            )
        ]

    def test_rejected_when_income_drops(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """
        Код R2.2: Резкое изменение данных профиля.
        Правило: Текущий доход ≤ INCOME_FALL_MULTIPLIER * прошлый -> отказ.
        """
        today = _today()
        last_loan = make_loan(
            PHONE,
            issue_date=today - timedelta(days=10),
            term_days=30,
            status=OPEN,
            close_date=None,
        )
        data_service_mock.seed(
            PHONE,
            profile=make_profile(monthly_income=60_000),
            history=[last_loan],
        )
        request_data = {
            "phone": PHONE,
            "current_profile": make_profile(monthly_income=30_000),
        }

        response = client.post(REPEATER_URL, json=request_data)
        response_data = response.json()

        assert response.status_code == status.HTTP_200_OK
        assert response_data["decision"] == REJECTED
        assert response_data["reasons"] == [
            RejectionReason.CRITICAL_INCOME_DECREASING.value.format(
                percent=50.0
            )
        ]

    def test_rejected_when_employment_type_changes(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """
        Код R2.3: Резкое изменение данных профиля.
        Правило: Изменение employment_type с full_time на
        freelance или unemployed -> отказ.
        """
        today = _today()
        last_loan = make_loan(
            PHONE,
            issue_date=today - timedelta(days=10),
            term_days=30,
            status=OPEN,
            close_date=None,
        )
        data_service_mock.seed(
            PHONE,
            profile=make_profile(employment_type=FULL_TIME),
            history=[last_loan],
        )
        request_data = {
            "phone": PHONE,
            "current_profile": make_profile(employment_type=FREELANCE),
        }

        response = client.post(REPEATER_URL, json=request_data)
        response_data = response.json()

        assert response.status_code == status.HTTP_200_OK
        assert response_data["decision"] == REJECTED
        assert response_data["reasons"] == [
            RejectionReason.EMPLOYMENT_CHANGING.value.format(
                employment_type=FREELANCE
            )
        ]

    def test_rejected_with_multiple_reasons(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """Несколько причин в порядке проверок."""
        today = _today()
        last_loan = make_loan(
            PHONE,
            issue_date=today - timedelta(days=20),
            term_days=5,
            status=OPEN,
            close_date=None,
        )
        data_service_mock.seed(
            PHONE,
            profile=make_profile(
                monthly_income=5_000,
                employment_type=FULL_TIME
            ),
            history=[last_loan],
        )
        request_data = {
            "phone": PHONE,
            "current_profile": make_profile(
                monthly_income=5_000,
                employment_type=UNEMPLOYED,
            ),
        }

        response = client.post(REPEATER_URL, json=request_data)
        response_data = response.json()

        assert response.status_code == status.HTTP_200_OK
        assert response_data["decision"] == REJECTED
        assert response_data["reasons"] == [
            RejectionReason.MONTHLY_INCOME_BELOW_MINIMUM.value,
            RejectionReason.UNEMPLOYED_TYPE.value,
            RejectionReason.OVERDUE_LOAN.value,
            RejectionReason.EMPLOYMENT_CHANGING.value.format(
                employment_type=UNEMPLOYED
            ),
        ]


class TestRepeaterValidation:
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
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
        phone: str,
    ) -> None:
        """Неправильно указан номер телефона."""
        request_data = {"phone": phone, "current_profile": make_profile()}

        response = client.post(REPEATER_URL, json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
        assert data_service_mock.requests == []

    @pytest.mark.parametrize(
        "age",
        [
            pytest.param(-5, id="below_zero"),
            pytest.param(121, id="above_max"),
        ],
    )
    def test_invalid_age(self, client: TestClient, age: int) -> None:
        """Неправильно указан возраст."""
        request_data = {
            "phone": PHONE,
            "current_profile": make_profile(age=age),
        }

        response = client.post(REPEATER_URL, json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_invalid_monthly_income(self, client: TestClient) -> None:
        """Неправильно указан доход."""
        request_data = {
            "phone": PHONE,
            "current_profile": make_profile(monthly_income=-10_000),
        }

        response = client.post(REPEATER_URL, json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_invalid_employment_type(self, client: TestClient) -> None:
        """Неправильно указан тип занятости."""
        request_data = {
            "phone": PHONE,
            "current_profile": make_profile(employment_type="полная занятость")
        }

        response = client.post(REPEATER_URL, json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_missing_phone(self, client: TestClient) -> None:
        """Отсутствует поле phone."""
        request_data = {"current_profile": make_profile()}

        response = client.post(REPEATER_URL, json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_missing_current_profile(self, client: TestClient) -> None:
        """Отсутствует поле current_profile."""
        request_data = {"phone": PHONE}

        response = client.post(REPEATER_URL, json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_extra_field_in_profile(self, client: TestClient) -> None:
        """В запросе передано дополнительное поле в current_profile."""
        profile = make_profile()
        profile["extra_field"] = "value"
        request_data = {"phone": PHONE, "current_profile": profile}

        response = client.post(REPEATER_URL, json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_extra_field_in_request(self, client: TestClient) -> None:
        """Лишнее поле в корне запроса."""
        request_data = {
            "phone": PHONE,
            "current_profile": make_profile(),
            "extra_field": "value",
        }

        response = client.post(REPEATER_URL, json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


class TestRepeaterDataServiceErrors:
    """Обработка ошибок data-service при GET."""

    def test_error_502_when_data_service_returns_404(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """antifraud-service взовращает 502, если GET-запрос вернул 404."""
        request_data = {"phone": PHONE, "current_profile": make_profile()}

        response = client.post(REPEATER_URL, json=request_data)

        assert response.status_code == status.HTTP_502_BAD_GATEWAY
        assert len(data_service_mock.requests) == 1
        assert data_service_mock.get_calls == [PHONE]

    def test_returns_502_when_get_fails(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """GET /user-data после всех ретраев отдаёт 502."""
        request_data = {"phone": PHONE, "current_profile": make_profile()}
        data_service_mock.seed(PHONE, profile=make_profile(), history=[])
        data_service_mock.fail_get(times=10)

        response = client.post(REPEATER_URL, json=request_data)

        assert response.status_code == status.HTTP_502_BAD_GATEWAY
        assert len(data_service_mock.requests) == 2

    def test_returns_502_when_transport_error(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """ConnectTimeout после всех ретраев отдаёт 502."""
        request_data = {"phone": PHONE, "current_profile": make_profile()}
        data_service_mock.seed(PHONE, profile=make_profile(), history=[])
        data_service_mock.fail_get_transport(times=10)

        response = client.post(REPEATER_URL, json=request_data)

        assert response.status_code == status.HTTP_502_BAD_GATEWAY
        assert len(data_service_mock.requests) == 2

    def test_retries_on_transient_5xx_then_succeeds(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """Ошибка 500 на GET, ретрай, успех."""
        request_data = {"phone": PHONE, "current_profile": make_profile()}
        data_service_mock.seed(PHONE, profile=make_profile(), history=[])
        data_service_mock.fail_get(times=1)

        response = client.post(REPEATER_URL, json=request_data)

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"decision": PASSED, "reasons": []}
        assert len(data_service_mock.requests) == 2

    def test_retries_on_transient_timeout_then_succeeds(
        self,
        client: TestClient,
        data_service_mock: DataServiceMock,
    ) -> None:
        """Один таймаут, затем успех."""
        request_data = {"phone": PHONE, "current_profile": make_profile()}
        data_service_mock.seed(PHONE, profile=make_profile(), history=[])
        data_service_mock.fail_get_transport(times=1)

        response = client.post(REPEATER_URL, json=request_data)

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"decision": PASSED, "reasons": []}
        assert len(data_service_mock.requests) == 2
