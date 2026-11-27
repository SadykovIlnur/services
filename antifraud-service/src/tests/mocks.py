import time
from typing import Any

import httpx

from app.clients.redis_client import RedisClient
from app.constants import ATTEMPTS_WINDOW
from app.exceptions.redis_exceptions import RedisClientError


class DataServiceMock:
    """Мок HTTP-ответов data-service."""

    def __init__(self) -> None:
        self._users: dict[str, dict[str, Any]] = {}
        self._get_failures_remaining = 0
        self._get_failure_status = 500
        self.get_calls: list[str] = []
        self._get_transport_failures_remaining = 0
        self.requests: list[httpx.Request] = []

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
        """Возвращает сохранённого пользователя или None."""
        return self._users.get(phone)

    def require_user(self, phone: str) -> dict[str, Any]:
        """Возвращает пользователя; падает, если его нет."""
        user = self._users.get(phone)
        assert user is not None, (
            f"Пользователь {phone} отсутствует в test_data data-service"
        )
        return user

    def fail_get(self, times: int, status_code: int = 500) -> None:
        """Первые times GET-запросов будут отдавать status_code."""
        self._get_failures_remaining = times
        self._get_failure_status = status_code

    def handle(self, request: httpx.Request) -> httpx.Response:
        """Точка входа MockTransport: маршрутизирует запрос по методу."""
        self.requests.append(request)
        if request.method == "GET":
            return self._handle_get(request)
        return httpx.Response(405, json={"detail": "Метод не доступен"})

    def _handle_get(self, request: httpx.Request) -> httpx.Response:
        """Обрабатывает GET /user-data: сбои, поиск, 200/404."""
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

    def fail_get_transport(self, times: int = 1) -> None:
        """Первые times GET-запросов бросят ConnectTimeout."""
        self._get_transport_failures_remaining = times


class FakeRedisClient(RedisClient):
    """In-memory замена RedisClient."""

    def __init__(self) -> None:
        self._attempts: dict[str, list[float]] = {}
        self.fail_set: bool = False

    async def set_attempt(self, phone: str) -> int:
        """
        Регистрирует попытку и возвращает число заявок в окне ATTEMPTS_WINDOW.
        """
        if self.fail_set:
            raise RedisClientError("Redis is unavailable")
        now = time.time()
        window_start = now - ATTEMPTS_WINDOW
        recent_attempts = [
            timestamp
            for timestamp in self._attempts.get(phone, [])
            if timestamp > window_start
        ]
        recent_attempts.append(now)
        self._attempts[phone] = recent_attempts
        return len(recent_attempts)

    async def close(self) -> None:
        """Сбрасывает состояние."""
        self._attempts.clear()
