from datetime import UTC, date, datetime, timedelta
import json
from unittest.mock import AsyncMock, MagicMock
from typing import Any

import httpx
import pytest

from app.clients.antifraud_service import AntifraudServiceClient
from app.clients.data_service import DataServiceClient
from app.config.config import (
    AntifraudServiceConfig,
    DataServiceConfig,
    RetriesConfig
)
from app.constants import (
    ANTIFRAUD_PASSED,
    CLOSED,
    FULL_TIME,
    OPEN,
    PIONEER,
    PRIME_CREDIT,
    LOYALTY_LOAN,
    REPEATER,
    AntifraudDecisionType,
)
from tests.constants import PHONE


class DataServiceMock:
    """Мок HTTP-ответов data-service."""

    def __init__(self) -> None:
        self._users: dict[str, dict[str, Any]] = {}
        self._get_failures_remaining = 0
        self._get_failure_status = 500
        self.get_calls: list[str] = []
        self._get_transport_failures_remaining = 0

    def seed(
        self,
        phone: str,
        profile: dict[str, Any],
        history: list[dict[str, Any]],
    ) -> None:
        """Сохраняет профиль и историю клиента в фейковое хранилище."""
        self._users[phone] = {
            "profile": profile,
            "history": list(history),
        }

    def get_user(self, phone: str) -> dict[str, Any] | None:
        return self._users.get(phone)

    def require_user(self, phone: str) -> dict[str, Any]:
        """Возвращает пользователя; падает, если его нет."""
        user = self._users.get(phone)
        assert user is not None, (
            f"Пользователь {phone} отсутствует в test_data data-service"
        )
        return user

    def fail_get(self, times: int, status: int = 500) -> None:
        """Первые times GET-запросов будут отдавать status."""
        self._get_failures_remaining = times
        self._get_failure_status = status

    def fail_get_transport(self, times: int = 1) -> None:
        """Первые times GET-запросов бросят ConnectTimeout."""
        self._get_transport_failures_remaining = times

    def handle(self, request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return self._handle_get(request)
        return httpx.Response(405, json={"detail": "Метод не доступен"})

    def _handle_get(self, request: httpx.Request) -> httpx.Response:
        phone = request.url.params.get("phone", "")
        self.get_calls.append(phone)

        if self._get_transport_failures_remaining > 0:
            self._get_transport_failures_remaining -= 1
            raise httpx.ConnectTimeout("Сетевая ошибка")

        if self._get_failures_remaining > 0:
            self._get_failures_remaining -= 1
            return httpx.Response(
                self._get_failure_status, json={"detail": "Отказ сервиса"}
            )

        user = self._users.get(phone)
        if user is None:
            return httpx.Response(404, json={"detail": "Клиент не найден"})
        return httpx.Response(
            200,
            json={
                "phone": phone,
                "profile": user["profile"],
                "history": user["history"],
            },
        )


class AntifraudServiceMock:
    """Мок HTTP-ответов antifraud-service."""

    def __init__(self) -> None:
        self._decisions: dict[str, AntifraudDecisionType] = {}
        self._default_decision: AntifraudDecisionType = ANTIFRAUD_PASSED
        self._failures_remaining = 0
        self._failure_status = 500
        self._transport_failures_remaining = 0
        self.pioneer_calls: list[dict[str, Any]] = []
        self.repeater_calls: list[dict[str, Any]] = []

    def set_decision(
        self, phone: str, decision: AntifraudDecisionType
    ) -> None:
        """Решение antifraud-service для конкретного клиента."""
        self._decisions[phone] = decision

    def set_default_decision(self, decision: AntifraudDecisionType) -> None:
        """Решение по умолчанию для всех клиентов."""
        self._default_decision = decision

    def fail(self, times: int, status: int = 500) -> None:
        """Первые times запросов будут отдавать status."""
        self._failures_remaining = times
        self._failure_status = status

    def fail_transport(self, times: int = 1) -> None:
        """Первые times запросов бросят ConnectTimeout."""
        self._transport_failures_remaining = times

    def handle(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if PIONEER in path:
            return self._handle_pioneer(request)
        if REPEATER in path:
            return self._handle_repeater(request)
        raise AssertionError(
            f"AntifraudServiceMock: неожиданный путь {path!r}."
        )

    def _handle_pioneer(self, request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content)
        user_data = payload.get("user_data", {})
        phone = user_data.get("phone", "")
        self.pioneer_calls.append({"phone": phone, "user_data": user_data})
        return self._respond(phone)

    def _handle_repeater(self, request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content)
        phone = payload.get("phone", "")
        self.repeater_calls.append(
            {
                "phone": phone,
                "current_profile": payload.get("current_profile"),
            }
        )
        return self._respond(phone)

    def _respond(self, phone: str) -> httpx.Response:
        if self._transport_failures_remaining > 0:
            self._transport_failures_remaining -= 1
            raise httpx.ConnectTimeout("Сетевая ошибка")
        if self._failures_remaining > 0:
            self._failures_remaining -= 1
            return httpx.Response(
                self._failure_status, json={"detail": "Отказ сервиса"}
            )
        decision = self._decisions.get(phone, self._default_decision)
        return httpx.Response(
            200, json={"decision": decision, "reasons": []}
        )


def make_client(
    test_data: DataServiceMock,
    *,
    max_attempts: int = 2,
) -> DataServiceClient:
    """Создаёт DataServiceClient с MockTransport."""
    config = DataServiceConfig(
        base_url="http://data-service",
        timeout=5,
        retries=RetriesConfig(max_attempts=max_attempts, delay=0),
    )
    transport = httpx.MockTransport(test_data.handle)
    return DataServiceClient(config, transport=transport)


def make_antifraud_client(
    mock: AntifraudServiceMock,
    *,
    max_attempts: int = 2,
) -> AntifraudServiceClient:
    """Создаёт AntifraudServiceClient с MockTransport."""
    config = AntifraudServiceConfig(
        base_url="http://antifraud-service",
        timeout=5,
        retries=RetriesConfig(max_attempts=max_attempts, delay=0),
    )
    transport = httpx.MockTransport(mock.handle)
    return AntifraudServiceClient(config, transport=transport)


def fake_aiokafka_producer(monkeypatch: pytest.MonkeyPatch) -> AsyncMock:
    """Подменяет AIOKafkaProducer на AsyncMock."""
    fake = AsyncMock()
    monkeypatch.setattr(
        "app.clients.kafka_producer.AIOKafkaProducer",
        MagicMock(return_value=fake),
    )
    return fake


def _make_loan_id(phone: str, issue_date: date, suffix: str = "120000") -> str:
    return f"loan_{phone}_{issue_date.strftime('%Y%m%d')}{suffix}"


def _loan(
    phone: str,
    *,
    product_name: str,
    amount: int,
    issue_date: date,
    term_days: int,
    status: str,
    close_date: date | None,
) -> dict[str, Any]:
    return {
        "loan_id": _make_loan_id(phone, issue_date),
        "product_name": product_name,
        "amount": amount,
        "issue_date": issue_date.isoformat(),
        "term_days": term_days,
        "status": status,
        "close_date": close_date.isoformat() if close_date else None,
    }


def seed_user(
    mock: DataServiceMock,
    profile_factory,
    phone: str = PHONE,
) -> None:
    """Заполняет мок профилем клиента без истории."""
    mock.seed(phone, profile_factory().model_dump(), [])


def seed_default_users(test_data: DataServiceMock) -> None:
    """Наполняет фейковый data-service тестовыми данными."""
    today = datetime.now(tz=UTC).date()

    def profile(
        age: int,
        income: int,
        employment: str = FULL_TIME,
        has_property: bool = True,
    ) -> dict[str, Any]:
        return {
            "age": age,
            "monthly_income": income,
            "employment_type": employment,
            "has_property": has_property,
        }

    # 1. Высокий балл
    test_data.seed(
        "79111111111",
        profile(30, 80_000),
        [
            _loan(
                "79111111111",
                product_name=PRIME_CREDIT,
                amount=150_000,
                issue_date=today - timedelta(days=730),
                term_days=90,
                status=CLOSED,
                close_date=today - timedelta(days=640),
            ),
            _loan(
                "79111111111",
                product_name=PRIME_CREDIT,
                amount=150_000,
                issue_date=today - timedelta(days=200),
                term_days=90,
                status=CLOSED,
                close_date=today - timedelta(days=110),
            ),
        ],
    )

    # 2. 8 баллов
    test_data.seed(
        "79111111112",
        profile(25, 15_000),
        [
            _loan(
                "79111111112",
                product_name=PRIME_CREDIT,
                amount=40_000,
                issue_date=today - timedelta(days=200),
                term_days=90,
                status=CLOSED,
                close_date=today - timedelta(days=110),
            ),
        ],
    )

    # 3. 7 баллов
    test_data.seed(
        "79111111113",
        profile(30, 35_000, employment="freelance", has_property=False),
        [
            _loan(
                "79111111113",
                product_name=LOYALTY_LOAN,
                amount=40_000,
                issue_date=today - timedelta(days=30),
                term_days=30,
                status=CLOSED,
                close_date=today - timedelta(days=1),
            ),
        ],
    )

    # 4. Отказ: возраст < 18
    test_data.seed(
        "79111111114",
        profile(17, 50_000, has_property=False),
        [],
    )

    # 5. Отказ: 180-дневное правило
    test_data.seed(
        "79111111115",
        profile(35, 60_000),
        [
            _loan(
                "79111111115",
                product_name=PRIME_CREDIT,
                amount=150_000,
                issue_date=today - timedelta(days=200),
                term_days=250,
                status=OPEN,
                close_date=None,
            ),
        ],
    )

    # 6. Отказ: низкий балл (5)
    test_data.seed(
        "79111111116",
        profile(20, 15_000, employment="freelance", has_property=False),
        [
            _loan(
                "79111111116",
                product_name=LOYALTY_LOAN,
                amount=50_000,
                issue_date=today - timedelta(days=100),
                term_days=30,
                status=CLOSED,
                close_date=today - timedelta(days=70),
            ),
        ],
    )

    # 7. Отказ: просрочка в истории
    test_data.seed(
        "79111111117",
        profile(30, 50_000, employment="freelance", has_property=False),
        [
            _loan(
                "79111111117",
                product_name=LOYALTY_LOAN,
                amount=50_000,
                issue_date=today - timedelta(days=240),
                term_days=30,
                status=CLOSED,
                close_date=today - timedelta(days=20),
            ),
        ],
    )

    # 13. Отказ: просрочка (открытый кредит)
    test_data.seed(
        "79211111121",
        profile(30, 80_000),
        [
            _loan(
                "79211111121",
                product_name=PRIME_CREDIT,
                amount=150_000,
                issue_date=today - timedelta(days=100),
                term_days=90,
                status=OPEN,
                close_date=None,
            ),
        ],
    )

    # 14. Второй открытый кредит — успешный сценарий
    test_data.seed(
        "79111111131",
        profile(35, 60_000),
        [
            _loan(
                "79111111131",
                product_name=PRIME_CREDIT,
                amount=150_000,
                issue_date=today - timedelta(days=60),
                term_days=90,
                status=OPEN,
                close_date=None,
            ),
        ],
    )
