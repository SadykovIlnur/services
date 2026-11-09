import asyncio
import logging

from fastapi import HTTPException, status
import httpx

from app.config.config import DataServiceConfig
from app.constants import PRODUCTS_ENDPOINT, USER_DATA_ENDPOINT, FlowType
from app.schemas.product import CreditProduct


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

    async def _get_data_with_retries(
        self,
        endpoint: str,
        params: dict[str, str],
        log_context: str,
    ) -> httpx.Response:
        """
        Модель запросов. Выполняет GET-запрос с ретраями.
        Ретраит запрос при таймаутах, сетевых ошибках, 5xx.
        При исчерпании попыток — 502.
        """
        max_attempts = self._config.retries.max_attempts
        delay = self._config.retries.delay
        last_error: object = "unknown error"

        for attempt in range(1, max_attempts + 1):
            try:
                response = await self._client.get(endpoint, params=params)
            except httpx.TimeoutException as exception:
                last_error = f"timeout: {exception!r}"
                self._log(
                    logging.WARNING,
                    "data-service timeout",
                    endpoint,
                    log_context,
                    attempt,
                    max_attempts,
                    exception,
                )
            except httpx.HTTPError as exception:
                last_error = f"http error: {exception!r}"
                self._log(
                    logging.WARNING,
                    "data-service http error",
                    endpoint,
                    log_context,
                    attempt,
                    max_attempts,
                    exception,
                )
            else:
                if response.status_code < 500:
                    return response
                last_error = f"status={response.status_code}"
                self._log(
                    logging.WARNING,
                    "data-service server error",
                    endpoint,
                    log_context,
                    attempt,
                    max_attempts,
                    response.status_code,
                )

            if attempt < max_attempts:
                await asyncio.sleep(delay)

        self._log(
            logging.ERROR,
            "data-service is unavailable",
            endpoint,
            log_context,
            max_attempts,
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
        endpoint: str,
        context: str,
        attempt: int,
        max_attempts: int,
        error: object = "-",
    ) -> None:
        logger.log(
            level,
            "%s: endpoint=%s %s attempt=%d/%d error=%s",
            message,
            endpoint,
            context,
            attempt,
            max_attempts,
            error,
        )

    @staticmethod
    def _service_unavailable(status_code: int) -> HTTPException:
        logger.error("data-service returned unexpected status=%s", status_code)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="data-service is unavailable",
        )

    async def user_existance(self, phone: str) -> bool:
        """
        Проверяет наличие пользователя в data-service. Возвращает True/False.
        """
        response = await self._get_data_with_retries(
            USER_DATA_ENDPOINT,
            params={"phone": phone},
            log_context=f"phone={phone}",
        )
        if response.status_code == status.HTTP_200_OK:
            return True
        if response.status_code == status.HTTP_404_NOT_FOUND:
            return False
        raise self._service_unavailable(response.status_code)

    async def get_products(self, flow_type: FlowType) -> list[CreditProduct]:
        """
        Запрашивает продукты для указанного flow_type.
        Возвращает список кредитных продуктов.
        """
        response = await self._get_data_with_retries(
            PRODUCTS_ENDPOINT,
            params={"flow_type": flow_type},
            log_context=f"flow_type={flow_type}",
        )
        if response.status_code != status.HTTP_200_OK:
            self._service_unavailable(response.status_code)

        try:
            product_list = response.json()
            return [
                CreditProduct.model_validate(product)
                for product in product_list
            ]
        except (TypeError, ValueError) as exception:
            logger.exception(
                "Invalid products from data-service: %r", exception
            )
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="data-service returned invalid products",
            ) from None
