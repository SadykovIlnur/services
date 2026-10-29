import httpx
import pytest

from app.exceptions.data_service_exceptions import DataServiceError
from app.schemas.data_service import UserDataRequest
from tests.constants import PHONE
from tests.mocks import DataServiceMock, make_client, seed_user


class TestGetUserData:
    """Корректная работа метода get_user_data."""

    @pytest.mark.asyncio
    async def test_returns_data_on_200(
        self,
        data_service_profile_factory,
    ) -> None:
        """Статус 200, возвращается UserDataResponse."""
        mock = DataServiceMock()
        seed_user(mock, data_service_profile_factory)
        client = make_client(mock)

        async with client:
            result = await client.get_user_data(PHONE)
        assert result is not None
        assert result.phone == PHONE

    @pytest.mark.asyncio
    async def test_returns_none_on_404(self) -> None:
        """Ошибка 404, возвращается None."""
        mock = DataServiceMock()
        client = make_client(mock)

        async with client:
            result = await client.get_user_data(PHONE)
        assert result is None

    @pytest.mark.asyncio
    async def test_4xx_without_retries(self) -> None:
        """Ошибка 4xx, DataServiceError без повторных попыток."""
        mock = DataServiceMock()
        mock.fail_get(times=10, status=400)
        client = make_client(mock, max_attempts=3)

        async with client:
            with pytest.raises(DataServiceError):
                await client.get_user_data(PHONE)
        assert len(mock.get_calls) == 1

    @pytest.mark.asyncio
    async def test_retries_5xx_with_succeed(
        self,
        data_service_profile_factory,
    ) -> None:
        """Ошибка 5xx на первой попытке, 200 на второй."""
        mock = DataServiceMock()
        seed_user(mock, data_service_profile_factory)
        mock.fail_get(times=1)
        client = make_client(mock, max_attempts=2)

        async with client:
            result = await client.get_user_data(PHONE)
        assert result is not None
        assert len(mock.get_calls) == 2

    @pytest.mark.asyncio
    async def test__data_service_error_after_all_retries(self) -> None:
        """Ошибка 5xx на всех попытках, DataServiceError."""
        mock = DataServiceMock()
        mock.fail_get(times=10)
        client = make_client(mock, max_attempts=2)

        async with client:
            with pytest.raises(DataServiceError):
                await client.get_user_data(PHONE)
        assert len(mock.get_calls) == 2

    @pytest.mark.asyncio
    async def test_transport_error_with_succeed(
        self,
        data_service_profile_factory,
    ) -> None:
        """Транспортная ошибка повторяется, затем успех."""
        mock = DataServiceMock()
        seed_user(mock, data_service_profile_factory)
        mock.fail_get_transport(times=1)
        client = make_client(mock, max_attempts=2)

        async with client:
            result = await client.get_user_data(PHONE)
        assert result is not None
        assert len(mock.get_calls) == 2

    @pytest.mark.asyncio
    async def test_transport_http_error(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Ошибка httpx.HTTPError, сразу DataServiceError."""
        mock = DataServiceMock()
        client = make_client(mock, max_attempts=3)
        calls = []

        async def fake_request(*args: object, **kwargs: object) -> object:
            calls.append(1)
            raise httpx.TooManyRedirects("TooManyRedirects")

        monkeypatch.setattr(client._client, "request", fake_request)

        async with client:
            with pytest.raises(DataServiceError):
                await client.get_user_data(PHONE)
        assert len(calls) == 1


class TestPutUserData:
    """Корректная работа метода put_user_data."""

    @pytest.mark.asyncio
    async def test_success_sends(self, data_service_profile_factory) -> None:
        """Успешный PUT-запрос, нет None-полей."""
        mock = DataServiceMock()
        client = make_client(mock)
        request_data = UserDataRequest(
            phone=PHONE,
            profile=data_service_profile_factory(),
        )

        async with client:
            await client.put_user_data(request_data)
        body = mock.put_calls[0]

        assert len(mock.put_calls) == 1
        assert body["phone"] == PHONE
        assert body["profile"]["age"] == 28
        assert "loan_entry" not in body

    @pytest.mark.asyncio
    async def test_raises_4xx_without_retries(
        self,
        data_service_profile_factory,
    ) -> None:
        """Ошибка 4xx, DataServiceError без повторных попыток."""
        mock = DataServiceMock()
        mock.fail_put(times=10, status=422)
        client = make_client(mock, max_attempts=3)
        request_data = UserDataRequest(
            phone=PHONE,
            profile=data_service_profile_factory(),
        )

        async with client:
            with pytest.raises(DataServiceError):
                await client.put_user_data(request_data)

        assert len(mock.put_calls) == 1


@pytest.mark.asyncio
async def test_close_underlying_client() -> None:
    """Корректная работа метода close."""
    client = make_client(DataServiceMock())
    await client.close()

    assert client._client.is_closed
