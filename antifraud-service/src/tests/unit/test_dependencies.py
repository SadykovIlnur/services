from unittest.mock import MagicMock

from starlette.requests import Request

from app.dependencies import get_data_service_client, get_redis_client


def _make_request(state: object) -> Request:
    """Создаёт Request с заданным app.state."""
    app_mock = MagicMock()
    app_mock.state = state
    scope = {"type": "http", "app": app_mock}
    return Request(scope)


def test_get_data_service_client() -> None:
    """Корректная работа DI-провайдера HTTP-клиента data-service."""
    client = MagicMock()
    state = MagicMock()
    state.data_service_client = client
    request = _make_request(state)

    assert get_data_service_client(request) is client


def test_get_redis_client() -> None:
    """Корректная работа DI-провайдера Redis-клиента."""
    client = MagicMock()
    state = MagicMock()
    state.redis_client = client
    request = _make_request(state)

    assert get_redis_client(request) is client
