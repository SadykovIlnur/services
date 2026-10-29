import asyncio
import logging
from typing import Any

import httpx

from app.config.config import DataServiceConfig
from app.constants import USER_DATA_ENDPOINT
from app.exceptions.data_service_exceptions import DataServiceError
from app.schemas.data_service import UserDataRequest, UserDataResponse


logger = logging.getLogger(__name__)


class DataServiceClient:
    """Асинхронный HTTP-клиент для data-service."""

    def __init__(
        self,
        config: DataServiceConfig,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._config = config
        self._client = httpx.AsyncClient(
            base_url=config.base_url,
            timeout=config.timeout,
            transport=transport,
        )

    async def __aenter__(self) -> "DataServiceClient":
        return self

    async def __aexit__(self, *args: object) -> None:
        await self.close()

    async def close(self) -> None:
        """Закрывает HTTP-соединения."""
        await self._client.aclose()

    async def _send_request(
        self,
        method: str,
        *,
        params: dict[str, str] | None = None,
        json: dict[str, Any] | None = None,
    ) -> httpx.Response:
        """
        Выполняет HTTP-запрос в data-service.
        Ретраит запрос при таймаутах, сетевых ошибках.
        При ошибке 5xx после всех попыток бросает DataServiceError.
        """
        max_attempts = self._config.retries.max_attempts
        delay = self._config.retries.delay
        last_error: str | None = None

        for attempt in range(1, max_attempts + 1):
            is_last = attempt == max_attempts
            try:
                response = await self._client.request(
                    method, USER_DATA_ENDPOINT, params=params, json=json
                )
            except httpx.TransportError as exception:
                last_error = f"{type(exception).__name__}: {exception!r}"
                self._log_attempt(
                    logging.WARNING,
                    "transport error",
                    method,
                    attempt,
                    max_attempts,
                    exception,
                )
            except httpx.HTTPError as exception:
                raise DataServiceError(
                    f"HTTP-ошибка при обращении к data-service: {exception}"
                ) from exception
            else:
                if response.status_code < httpx.codes.INTERNAL_SERVER_ERROR:
                    return response
                last_error = f"status={response.status_code}"
                self._log_attempt(
                    logging.WARNING,
                    "server error",
                    method,
                    attempt,
                    max_attempts,
                    response.status_code,
                )

            if not is_last:
                await asyncio.sleep(delay)

        self._log_attempt(
            logging.ERROR,
            "data-service is unavailable",
            method,
            max_attempts,
            max_attempts,
            last_error,
        )
        raise DataServiceError(
            f"data-service is unavailable: {method} {USER_DATA_ENDPOINT} "
            f"({last_error})"
        )

    async def get_user_data(self, phone: str) -> UserDataResponse | None:
        """Возвращает данные клиента или None из data-service."""
        response = await self._send_request("GET", params={"phone": phone})
        if response.status_code == httpx.codes.NOT_FOUND:
            return None
        if not response.is_success:
            self._log_unexpected_response("GET", phone, response)
            raise DataServiceError(
                f"data-service вернул {response.status_code} "
                f"при GET {USER_DATA_ENDPOINT} (phone={phone})"
            )
        return UserDataResponse.model_validate(response.json())

    async def put_user_data(self, request: UserDataRequest) -> None:
        """Создаёт/обновляет данные клиента в data-service."""
        request_data = request.model_dump(mode="json", exclude_none=True)
        response = await self._send_request("PUT", json=request_data)
        if not response.is_success:
            self._log_unexpected_response("PUT", request.phone, response)
            raise DataServiceError(
                f"data-service вернул {response.status_code} "
                f"при PUT {USER_DATA_ENDPOINT} (phone={request.phone})"
            )

    @staticmethod
    def _log_attempt(
        level: int,
        message: str,
        method: str,
        attempt: int,
        max_attempts: int,
        error: object,
    ) -> None:
        logger.log(
            level,
            "%s: method=%s endpoint=%s attempt=%d/%d error=%s",
            message,
            method,
            USER_DATA_ENDPOINT,
            attempt,
            max_attempts,
            error,
        )

    @staticmethod
    def _log_unexpected_response(
        method: str,
        phone: str,
        response: httpx.Response,
    ) -> None:
        logger.error(
            "data-service unexpected status: method=%s endpoint=%s "
            "phone=%s status=%d",
            method,
            USER_DATA_ENDPOINT,
            phone,
            response.status_code,
        )
