import asyncio
import logging
from typing import Any

import httpx

from app.config.config import AntifraudServiceConfig
from app.constants import (
    ANTIFRAUD_PIONEER_ENDPOINT,
    ANTIFRAUD_REPEATER_ENDPOINT,
)
from app.exceptions.antifraud_service_exceptions import AntifraudServiceError
from app.schemas.antifraud_service import (
    AntifraudResponse,
    PioneerAntifraudRequest,
    RepeaterAntifraudRequest,
)
from app.schemas.credit_client import DataServiceProfile, UserData


logger = logging.getLogger(__name__)


class AntifraudServiceClient:
    """Асинхронный HTTP-клиент для antifraud-service."""

    def __init__(
        self,
        config: AntifraudServiceConfig,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._config = config
        self._client = httpx.AsyncClient(
            base_url=config.base_url,
            timeout=config.timeout,
            transport=transport,
        )

    async def __aenter__(self) -> "AntifraudServiceClient":
        return self

    async def __aexit__(self, *args: object) -> None:
        await self.close()

    async def close(self) -> None:
        """Закрывает HTTP-соединения."""
        await self._client.aclose()

    async def _send_request(
        self,
        endpoint: str,
        *,
        json: dict[str, Any] | None = None,
    ) -> httpx.Response:
        """
        Выполняет HTTP-запрос в antifraud-service.
        Ретраит запрос при таймаутах, сетевых ошибках.
        При ошибке 5xx после всех попыток бросает AntifraudServiceError.
        """
        max_attempts = self._config.retries.max_attempts
        delay = self._config.retries.delay
        last_error: str | None = None

        for attempt in range(1, max_attempts + 1):
            is_last = attempt == max_attempts
            try:
                response = await self._client.post(endpoint, json=json)
            except httpx.TransportError as exception:
                last_error = f"{type(exception).__name__}: {exception!r}"
                self._log_attempt(
                    logging.WARNING,
                    "transport error",
                    endpoint,
                    attempt,
                    max_attempts,
                    exception,
                )
            except httpx.HTTPError as exception:
                raise AntifraudServiceError(
                    f"HTTP-ошибка при обращении к antifraud-service: "
                    f"{exception}"
                ) from exception
            else:
                if response.status_code < httpx.codes.INTERNAL_SERVER_ERROR:
                    return response
                last_error = f"status={response.status_code}"
                self._log_attempt(
                    logging.WARNING,
                    "server error",
                    endpoint,
                    attempt,
                    max_attempts,
                    response.status_code,
                )

            if not is_last:
                await asyncio.sleep(delay)

        self._log_attempt(
            logging.ERROR,
            "antifraud-service is unavailable",
            endpoint,
            max_attempts,
            max_attempts,
            last_error,
        )
        raise AntifraudServiceError(
            f"antifraud-service is unavailable: POST {endpoint} ({last_error})"
        )

    def _parse_response(
        self,
        endpoint: str,
        response: httpx.Response,
    ) -> AntifraudResponse:
        """Парсит и валидирует ответ antifraud-service."""
        if not response.is_success:
            logger.error(
                "antifraud-service unexpected status: method=post endpoint=%s "
                "status=%d",
                endpoint,
                response.status_code,
            )
            raise AntifraudServiceError(
                f"antifraud-service вернул {response.status_code} "
                f"при POST {endpoint}"
            )
        return AntifraudResponse.model_validate(response.json())

    async def check_pioneer(self, user_data: UserData) -> AntifraudResponse:
        """
        Выполняет антифрод-проверку в antifraud-service (для pioneer-клиента).
        """
        request = PioneerAntifraudRequest(user_data=user_data)
        response = await self._send_request(
            ANTIFRAUD_PIONEER_ENDPOINT,
            json=request.model_dump(mode="json"),
        )
        return self._parse_response(ANTIFRAUD_PIONEER_ENDPOINT, response)

    async def check_repeater(
        self,
        phone: str,
        current_profile: DataServiceProfile,
    ) -> AntifraudResponse:
        """
        Выполняет антифрод-проверку в antifraud-service (для repeater-клиента).
        """
        request = RepeaterAntifraudRequest(
            phone=phone,
            current_profile=current_profile,
        )
        response = await self._send_request(
            ANTIFRAUD_REPEATER_ENDPOINT,
            json=request.model_dump(mode="json"),
        )
        return self._parse_response(ANTIFRAUD_REPEATER_ENDPOINT, response)

    @staticmethod
    def _log_attempt(
        level: int,
        message: str,
        endpoint: str,
        attempt: int,
        max_attempts: int,
        error: object,
    ) -> None:
        logger.log(
            level,
            "%s: method=post endpoint=%s attempt=%d/%d error=%s",
            message,
            endpoint,
            attempt,
            max_attempts,
            error,
        )
