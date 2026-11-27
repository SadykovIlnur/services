import logging

from fastapi import HTTPException, status

from app.antifraud.antifraud_rules import (
    PioneerAntifraudChecks,
    RepeaterAntifraudChecks,
)
from app.clients.data_service import DataServiceClient
from app.clients.redis_client import RedisClient
from app.constants import PASSED, REJECTED, USER_DATA_ENDPOINT
from app.exceptions.data_service_exceptions import DataServiceError
from app.exceptions.redis_exceptions import RedisClientError
from app.schemas.antifraud import (
    AntifraudResponse,
    PioneerAntifraudRequest,
    RepeaterAntifraudRequest,
)
from app.schemas.data_service import UserDataResponse


logger = logging.getLogger(__name__)


class BaseAntifraudService:
    """Базовый сервис антифрод-проверок."""

    def _build_response(self, reasons: list[str]) -> AntifraudResponse:
        """Формирует ответ антифрод-проверки по списку причин отказа."""
        if reasons:
            return AntifraudResponse(decision=REJECTED, reasons=reasons)
        return AntifraudResponse(decision=PASSED, reasons=[])


class PioneerAntifraudService(BaseAntifraudService):
    """Сервис антифрод-проверки для pioneer-клиента."""

    def __init__(self, redis_client: RedisClient) -> None:
        self.redis_client = redis_client

    async def _set_attempt_and_get_attempts_count(self, phone: str) -> int:
        """
        Сохраняет заявку в кэш Redis;
        возвращает кол-во выполненных заявок за ATTEMPTS_WINDOW время.
        """
        try:
            return await self.redis_client.set_attempt(phone)
        except RedisClientError as exception:
            logger.exception(
                "Не удалось сохранить заявку в Redis (phone=%s)", phone
            )
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Хранилище заявок недоступно.",
            ) from exception

    async def process(
        self,
        request: PioneerAntifraudRequest,
    ) -> AntifraudResponse:
        """
        Возвращает решение по антифрод-проверке на основе данных пользователя.
        Проверки: B1, B2, B3, P1, P2.
        Регистрирует заявки в Redis.
        Для клиента - pioneer.
        """
        attempts_count = await self._set_attempt_and_get_attempts_count(
            request.user_data.phone
        )
        reasons = PioneerAntifraudChecks().check(
            request.user_data, attempts_count
        )
        return self._build_response(reasons)


class RepeaterAntifraudService(BaseAntifraudService):
    """Сервис антифрод-проверки для repeater-клиента."""

    def __init__(self, data_service_client: DataServiceClient) -> None:
        self.data_service_client = data_service_client

    async def _receive_credit_client(self, phone: str) -> UserDataResponse:
        """
        Получает данные REPEATER-клиента из data-service.
        """
        try:
            credit_client = await self.data_service_client.get_user_data(phone)
        except DataServiceError as exception:
            logger.exception(
                "Не удалось получить данные клиента "
                "(phone=%s, endpoint=GET %s)",
                phone,
                USER_DATA_ENDPOINT,
            )
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Сервис данных недоступен.",
            ) from exception

        if credit_client is None:
            logger.error(
                "Клиент не найден в data-service (phone=%s, endpoint=GET %s)",
                phone,
                USER_DATA_ENDPOINT,
            )
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Клиент не найден в сервисе данных.",
            )

        return credit_client

    async def process(
        self,
        request: RepeaterAntifraudRequest,
    ) -> AntifraudResponse:
        """
        Возвращает решение по антифрод-проверке на основе данных пользователя.
        Проверки: B1, B2, B3, R1, R2.
        Запрашивает профиль и историю клиента из data-service.
        Для клиента - repeater.
        """
        credit_client = await self._receive_credit_client(request.phone)
        reasons = RepeaterAntifraudChecks().check(
            current_profile=request.current_profile,
            previous_profile=credit_client.profile,
            credit_history=credit_client.history,
        )
        return self._build_response(reasons)
