import httpx
import pytest

from app.constants import ANTIFRAUD_PASSED, ANTIFRAUD_REJECTED
from app.exceptions.antifraud_service_exceptions import AntifraudServiceError
from tests.constants import PHONE
from tests.mocks import AntifraudServiceMock, make_antifraud_client


class TestCheckPioneer:
    """Корректная работа метода check_pioneer."""

    @pytest.mark.asyncio
    async def test_returns_response_on_200(self, user_data_factory) -> None:
        """Статус 200, возвращается AntifraudResponse."""
        mock = AntifraudServiceMock()
        client = make_antifraud_client(mock)

        async with client:
            result = await client.check_pioneer(user_data_factory())

        assert result.decision == ANTIFRAUD_PASSED
        assert len(mock.pioneer_calls) == 1
        assert mock.pioneer_calls[0]["phone"] == PHONE
        assert mock.pioneer_calls[0]["user_data"]["age"] == 28

    @pytest.mark.asyncio
    async def test_returns_rejected_decision(
        self, user_data_factory
    ) -> None:
        """Antifraud вернул rejected, клиент пробрасывает решение."""
        mock = AntifraudServiceMock()
        mock.set_decision(PHONE, ANTIFRAUD_REJECTED)
        client = make_antifraud_client(mock)

        async with client:
            result = await client.check_pioneer(user_data_factory())

        assert result.decision == ANTIFRAUD_REJECTED

    @pytest.mark.asyncio
    async def test_4xx_without_retries(self, user_data_factory) -> None:
        """Ошибка 4xx, AntifraudServiceError без повторных попыток."""
        mock = AntifraudServiceMock()
        mock.fail(times=10, status=400)
        client = make_antifraud_client(mock, max_attempts=3)

        async with client:
            with pytest.raises(AntifraudServiceError):
                await client.check_pioneer(user_data_factory())

        assert len(mock.pioneer_calls) == 1

    @pytest.mark.asyncio
    async def test_retries_5xx_with_succeed(self, user_data_factory) -> None:
        """Ошибка 5xx на первой попытке, 200 на второй."""
        mock = AntifraudServiceMock()
        mock.fail(times=1)
        client = make_antifraud_client(mock, max_attempts=2)

        async with client:
            result = await client.check_pioneer(user_data_factory())

        assert result.decision == ANTIFRAUD_PASSED
        assert len(mock.pioneer_calls) == 2

    @pytest.mark.asyncio
    async def test_error_after_all_retries(self, user_data_factory) -> None:
        """Ошибка 5xx на всех попытках, AntifraudServiceError."""
        mock = AntifraudServiceMock()
        mock.fail(times=10)
        client = make_antifraud_client(mock, max_attempts=2)

        async with client:
            with pytest.raises(AntifraudServiceError):
                await client.check_pioneer(user_data_factory())

        assert len(mock.pioneer_calls) == 2

    @pytest.mark.asyncio
    async def test_transport_error_with_succeed(
        self, user_data_factory
    ) -> None:
        """Транспортная ошибка повторяется, затем успех."""
        mock = AntifraudServiceMock()
        mock.fail_transport(times=1)
        client = make_antifraud_client(mock, max_attempts=2)

        async with client:
            result = await client.check_pioneer(user_data_factory())

        assert result.decision == ANTIFRAUD_PASSED
        assert len(mock.pioneer_calls) == 2

    @pytest.mark.asyncio
    async def test_transport_http_error(
        self,
        user_data_factory,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Ошибка httpx.HTTPError, сразу AntifraudServiceError."""
        mock = AntifraudServiceMock()
        client = make_antifraud_client(mock, max_attempts=3)
        calls = []

        async def fake_post(*args: object, **kwargs: object) -> object:
            calls.append(1)
            raise httpx.TooManyRedirects("TooManyRedirects")

        monkeypatch.setattr(client._client, "post", fake_post)

        async with client:
            with pytest.raises(AntifraudServiceError):
                await client.check_pioneer(user_data_factory())

        assert len(calls) == 1


class TestCheckRepeater:
    """Корректная работа метода check_repeater."""

    @pytest.mark.asyncio
    async def test_returns_response_on_200(
        self, data_service_profile_factory
    ) -> None:
        """Статус 200, возвращается AntifraudResponse."""
        mock = AntifraudServiceMock()
        client = make_antifraud_client(mock)

        async with client:
            result = await client.check_repeater(
                PHONE, data_service_profile_factory()
            )

        assert result.decision == ANTIFRAUD_PASSED
        assert len(mock.repeater_calls) == 1
        assert mock.repeater_calls[0]["phone"] == PHONE
        assert mock.repeater_calls[0]["current_profile"]["age"] == 28

    @pytest.mark.asyncio
    async def test_returns_rejected_decision(
        self, data_service_profile_factory
    ) -> None:
        """Antifraud вернул rejected, клиент пробрасывает решение."""
        mock = AntifraudServiceMock()
        mock.set_decision(PHONE, ANTIFRAUD_REJECTED)
        client = make_antifraud_client(mock)

        async with client:
            result = await client.check_repeater(
                PHONE, data_service_profile_factory()
            )

        assert result.decision == ANTIFRAUD_REJECTED

    @pytest.mark.asyncio
    async def test_4xx_without_retries(
        self, data_service_profile_factory
    ) -> None:
        """Ошибка 4xx, AntifraudServiceError без повторных попыток."""
        mock = AntifraudServiceMock()
        mock.fail(times=10, status=400)
        client = make_antifraud_client(mock, max_attempts=3)

        async with client:
            with pytest.raises(AntifraudServiceError):
                await client.check_repeater(
                    PHONE, data_service_profile_factory()
                )

        assert len(mock.repeater_calls) == 1

    @pytest.mark.asyncio
    async def test_retries_5xx_with_succeed(
        self, data_service_profile_factory
    ) -> None:
        """Ошибка 5xx на первой попытке, 200 на второй."""
        mock = AntifraudServiceMock()
        mock.fail(times=1)
        client = make_antifraud_client(mock, max_attempts=2)

        async with client:
            result = await client.check_repeater(
                PHONE, data_service_profile_factory()
            )

        assert result.decision == ANTIFRAUD_PASSED
        assert len(mock.repeater_calls) == 2

    @pytest.mark.asyncio
    async def test_error_after_all_retries(
        self, data_service_profile_factory
    ) -> None:
        """Ошибка 5xx на всех попытках, AntifraudServiceError."""
        mock = AntifraudServiceMock()
        mock.fail(times=10)
        client = make_antifraud_client(mock, max_attempts=2)

        async with client:
            with pytest.raises(AntifraudServiceError):
                await client.check_repeater(
                    PHONE, data_service_profile_factory()
                )

        assert len(mock.repeater_calls) == 2

    @pytest.mark.asyncio
    async def test_transport_error_with_succeed(
        self, data_service_profile_factory
    ) -> None:
        """Транспортная ошибка повторяется, затем успех."""
        mock = AntifraudServiceMock()
        mock.fail_transport(times=1)
        client = make_antifraud_client(mock, max_attempts=2)

        async with client:
            result = await client.check_repeater(
                PHONE, data_service_profile_factory()
            )

        assert result.decision == ANTIFRAUD_PASSED
        assert len(mock.repeater_calls) == 2

    @pytest.mark.asyncio
    async def test_transport_http_error(
        self,
        data_service_profile_factory,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Ошибка httpx.HTTPError, сразу AntifraudServiceError."""
        mock = AntifraudServiceMock()
        client = make_antifraud_client(mock, max_attempts=3)
        calls = []

        async def fake_post(*args: object, **kwargs: object) -> object:
            calls.append(1)
            raise httpx.TooManyRedirects("TooManyRedirects")

        monkeypatch.setattr(client._client, "post", fake_post)

        async with client:
            with pytest.raises(AntifraudServiceError):
                await client.check_repeater(
                    PHONE, data_service_profile_factory()
                )

        assert len(calls) == 1


@pytest.mark.asyncio
async def test_close_underlying_client() -> None:
    """Корректная работа метода close."""
    client = make_antifraud_client(AntifraudServiceMock())
    await client.close()

    assert client._client.is_closed
