from collections.abc import Callable

import httpx
from fastapi import status

Handler = Callable[[httpx.Request], httpx.Response]


def static(response: httpx.Response) -> Handler:
    """Один и тот же ответ на любой запрос."""
    def handler(_request: httpx.Request) -> httpx.Response:
        return response
    return handler


def sequence(*responses: httpx.Response) -> Handler:
    """Отдаёт ответы по очереди; исчерпание — AssertionError."""
    queue = list(responses)

    def handler(_request: httpx.Request) -> httpx.Response:
        if not queue:
            raise AssertionError("Handler sequence exhausted")
        return queue.pop(0)
    return handler


def raises(exc_class: type[httpx.RequestError]) -> Handler:
    """Поднимает заданное httpx-исключение на каждый запрос."""
    def handler(request: httpx.Request) -> httpx.Response:
        raise exc_class("simulated", request=request)
    return handler


def with_requests(
    handler: Handler,
) -> tuple[Handler, list[httpx.Request]]:
    """Оборачивает handler, собирая все входящие запросы."""
    requests: list[httpx.Request] = []

    def wrapped(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return handler(request)

    return wrapped, requests


def ok(json: object | None = None) -> Handler:
    return static(
        httpx.Response(status.HTTP_200_OK, json={} if json is None else json)
    )


def not_found() -> Handler:
    return static(httpx.Response(status.HTTP_404_NOT_FOUND, json={}))


def bad_request() -> Handler:
    return static(httpx.Response(status.HTTP_400_BAD_REQUEST, json={}))


def unavailable() -> Handler:
    return static(httpx.Response(status.HTTP_503_SERVICE_UNAVAILABLE))
