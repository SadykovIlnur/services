import asyncio
import logging
from typing import Final

from fastapi import HTTPException, status
import httpx

from app.config.config import DataServiceConfig


logger = logging.getLogger(__name__)

USER_DATA_ENDPOINT: Final[str] = "/user-data"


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

    async def user_existance(self, phone: str) -> bool:
        """
        Проверяет наличие пользователя в data-service. Возвращает True/False.
        Ретраит запрос при таймаутах, сетевых ошибках.
        При исчерпании попыток или при неретраибельной ошибке вызывает 502.
        """
        max_attempts = self._config.retries.max_attempts
        delay = self._config.retries.delay
        last_error = "unknown error"

        for attempt in range(1, max_attempts + 1):
            try:
                response = await self._client.get(
                    USER_DATA_ENDPOINT, params={"phone": phone}
                )
            except httpx.TimeoutException as exception:
                last_error = f"timeout: {exception!r}"
                self._log(
                    logging.WARNING,
                    "data-service timeout",
                    attempt,
                    phone,
                    max_attempts,
                    exception,
                )
            except httpx.HTTPError as exception:
                last_error = f"http error: {exception!r}"
                self._log(
                    logging.WARNING,
                    "data-service http error",
                    attempt,
                    phone,
                    max_attempts,
                    exception,
                )
            else:
                if response.status_code == status.HTTP_200_OK:
                    return True
                if response.status_code == status.HTTP_404_NOT_FOUND:
                    return False

                last_error = f"status={response.status_code}"
                self._log(
                    logging.WARNING,
                    "data-service unexpected status",
                    attempt,
                    phone,
                    max_attempts,
                    response.status_code,
                )
                if response.status_code < 500:
                    break

            if attempt < max_attempts:
                await asyncio.sleep(delay)

        self._log(
            logging.ERROR,
            "data-service is unavailable",
            max_attempts,
            phone,
            max_attempts,
            last_error,
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="data-service is unavailable",
        )

    @staticmethod
    def _log(
        level: int,
        message: str,
        attempt: int,
        phone: str,
        max_attempts: int,
        error: object = "-",
    ) -> None:
        logger.log(
            level,
            "%s: phone=%s endpoint=%s attempt=%d/%d error=%s",
            message,
            phone,
            USER_DATA_ENDPOINT,
            attempt,
            max_attempts,
            error,
        )
