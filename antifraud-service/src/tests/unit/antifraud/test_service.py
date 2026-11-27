import pytest
from fastapi import HTTPException, status
from unittest.mock import AsyncMock, MagicMock

from app.antifraud.service import (
    PioneerAntifraudService,
    RepeaterAntifraudService,
)
from app.clients.data_service import DataServiceClient
from app.constants import MAX_ATTEMPTS_COUNT, PASSED, REJECTED, RejectionReason
from app.exceptions.data_service_exceptions import DataServiceError
from app.exceptions.redis_exceptions import RedisClientError
from app.schemas.antifraud import (
    PioneerAntifraudRequest,
    RepeaterAntifraudRequest,
)
from app.schemas.data_service import UserDataResponse
from tests.constants import PHONE
from tests.mocks import DataServiceMock, FakeRedisClient
from tests.unit.mocks import make_client, seed_user


class TestPioneerAntifraudProcess:
    """Корректная работа ф-ии pioneer_antifraud_process."""

    @pytest.mark.asyncio
    async def test_pioneer_passed(self, user_data_factory) -> None:
        """Валидный запрос -> PASSED."""
        request = PioneerAntifraudRequest(user_data=user_data_factory())
        service = PioneerAntifraudService(FakeRedisClient())

        response = await service.process(request)

        assert response.decision == PASSED
        assert response.reasons == []

    @pytest.mark.asyncio
    async def test_pioneer_rejected(self, user_data_factory) -> None:
        """Не валидный запрос -> REJECTED."""
        request = PioneerAntifraudRequest(user_data=user_data_factory(age=17))
        service = PioneerAntifraudService(FakeRedisClient())

        response = await service.process(request)

        assert response.decision == REJECTED
        assert response.reasons == [RejectionReason.AGE_BELOW_MINIMUM.value]

    @pytest.mark.asyncio
    async def test_pioneer_redis_error(self, user_data_factory) -> None:
        """Ошибка Redis -> HTTPException 502."""
        fake_redis = FakeRedisClient()
        fake_redis.fail_set = True
        request = PioneerAntifraudRequest(user_data=user_data_factory())
        service = PioneerAntifraudService(fake_redis)

        with pytest.raises(HTTPException) as exception:
            await service.process(request)

        assert exception.value.status_code == status.HTTP_502_BAD_GATEWAY

    @pytest.mark.asyncio
    async def test_pioneer_attempts_limit(self, user_data_factory) -> None:
        """Превышение лимита заявок -> REJECTED."""
        service = PioneerAntifraudService(FakeRedisClient())
        request = PioneerAntifraudRequest(user_data=user_data_factory())

        for _ in range(MAX_ATTEMPTS_COUNT):
            response = await service.process(request)
            assert response.decision == PASSED

        response = await service.process(request)
        assert response.decision == REJECTED


class TestRepeaterAntifraudProcess:
    """Корректная работа ф-ии repeater_antifraud_process."""

    @pytest.mark.asyncio
    async def test_repeater_passed(self, data_service_profile_factory) -> None:
        """Валидный запрос -> PASSED."""
        mock = DataServiceMock()
        seed_user(mock)
        request = RepeaterAntifraudRequest(
            phone=PHONE,
            current_profile=data_service_profile_factory(),
        )

        async with make_client(mock) as client:
            service = RepeaterAntifraudService(client)
            response = await service.process(request)

        assert response.decision == PASSED
        assert response.reasons == []

    @pytest.mark.asyncio
    async def test_repeater_rejected(
        self,
        data_service_profile_factory,
    ) -> None:
        """Не валидный запрос -> REJECTED."""
        mock = DataServiceMock()
        seed_user(mock)
        request = RepeaterAntifraudRequest(
            phone=PHONE,
            current_profile=data_service_profile_factory(age=17),
        )

        async with make_client(mock) as client:
            service = RepeaterAntifraudService(client)
            response = await service.process(request)

        assert response.decision == REJECTED
        assert response.reasons == [RejectionReason.AGE_BELOW_MINIMUM.value]

    @pytest.mark.asyncio
    async def test_data_service_error(
        self,
        data_service_profile_factory,
    ) -> None:
        """data-service недоступен -> HTTPException 502."""
        mock = DataServiceMock()
        mock.fail_get(times=10)
        request = RepeaterAntifraudRequest(
            phone=PHONE,
            current_profile=data_service_profile_factory(),
        )

        async with make_client(mock) as client:
            service = RepeaterAntifraudService(client)
            with pytest.raises(HTTPException) as exception:
                await service.process(request)

        assert exception.value.status_code == status.HTTP_502_BAD_GATEWAY

    @pytest.mark.asyncio
    async def test_client_not_found(
        self,
        data_service_profile_factory,
    ) -> None:
        """Клиент не найден (404) -> HTTPException 502."""
        mock = DataServiceMock()
        request = RepeaterAntifraudRequest(
            phone=PHONE,
            current_profile=data_service_profile_factory(),
        )

        async with make_client(mock) as client:
            service = RepeaterAntifraudService(client)
            with pytest.raises(HTTPException) as exception:
                await service.process(request)

        assert exception.value.status_code == status.HTTP_502_BAD_GATEWAY


class TestReceiveCreditClient:
    """Корректная работа функции _receive_credit_client."""

    @pytest.mark.asyncio
    async def test_mock_service_returns_client(
        self,
        data_service_profile_factory,
    ) -> None:
        """Успешный ответ data-service."""
        expected_user_data = UserDataResponse(
            phone=PHONE,
            profile=data_service_profile_factory(),
            history=[],
        )
        client = MagicMock(spec=DataServiceClient)
        client.get_user_data = AsyncMock(return_value=expected_user_data)
        service = RepeaterAntifraudService(client)

        result = await service._receive_credit_client(PHONE)

        assert result is expected_user_data
        client.get_user_data.assert_awaited_once_with(PHONE)

    @pytest.mark.asyncio
    async def test_returns_502(self) -> None:
        """data-service возвращает None, ошибка 502."""
        client = MagicMock(spec=DataServiceClient)
        client.get_user_data = AsyncMock(return_value=None)
        service = RepeaterAntifraudService(client)

        with pytest.raises(HTTPException) as exception:
            await service._receive_credit_client(PHONE)

        assert exception.value.status_code == status.HTTP_502_BAD_GATEWAY

    @pytest.mark.asyncio
    async def test_returns_502_on_data_service(self) -> None:
        """data-service недоступен, ошибка 502."""
        client = MagicMock(spec=DataServiceClient)
        client.get_user_data = AsyncMock(
            side_effect=DataServiceError("Сервис данных недоступен.")
        )
        service = RepeaterAntifraudService(client)

        with pytest.raises(HTTPException) as exception:
            await service._receive_credit_client(PHONE)

        assert exception.value.status_code == status.HTTP_502_BAD_GATEWAY


class TestSetAttemptAndGetAttemptsCount:
    """Корректная работа _set_attempt_and_get_attempts_count."""

    @pytest.mark.asyncio
    async def test_returns_count(self) -> None:
        """Возвращает число попыток из Redis."""
        redis_client = MagicMock()
        redis_client.set_attempt = AsyncMock(return_value=3)
        service = PioneerAntifraudService(redis_client)

        result = await service._set_attempt_and_get_attempts_count(PHONE)

        assert result == 3
        redis_client.set_attempt.assert_awaited_once_with(PHONE)

    @pytest.mark.asyncio
    async def test_redis_error_returns_502(self) -> None:
        """RedisClientError -> ошибка 502."""
        redis_client = MagicMock()
        redis_client.set_attempt = AsyncMock(
            side_effect=RedisClientError("Redis is unavailable")
        )
        service = PioneerAntifraudService(redis_client)

        with pytest.raises(HTTPException) as exception:
            await service._set_attempt_and_get_attempts_count(PHONE)

        assert exception.value.status_code == status.HTTP_502_BAD_GATEWAY
