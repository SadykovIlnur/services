import re
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException, status

from app.clients.data_service import DataServiceClient
from app.constants import (
    ACCEPTED,
    FREELANCE,
    LOAN_ID_PATTERN,
    LOAN_ID_TIMESTAMP_FORMAT,
    MICRO_LOAN,
    OPEN,
    PIONEER,
    PRIME_CREDIT,
    REJECTED,
)
from app.exceptions.data_service_exceptions import DataServiceError
from app.schemas.scoring import PioneerScoringRequest, RepeaterScoringRequest
from app.schemas.data_service import UserDataRequest, UserDataResponse
from app.scoring.services import (
    _build_history_record,
    _generate_loan_id,
    _receive_credit_client,
    _save_user_data,
    pioneer_scoring_process,
    repeater_scoring_process,
)
from tests.constants import PHONE
from tests.mocks import DataServiceMock, make_client, seed_user


class TestGenerateLoanId:
    """Корректная работа функции _generate_loan_id."""

    def test_loan_id_matches_pattern(self) -> None:
        """loan_id корректно создается."""
        loan_id = _generate_loan_id(PHONE)

        assert re.match(LOAN_ID_PATTERN, loan_id)

    def test_build_correct_timestamp(self) -> None:
        """Timestamp соответствует текущей дате."""
        loan_id = _generate_loan_id(PHONE)
        timestamp_str = loan_id.rsplit("_", 1)[-1]
        parsed_date = datetime.strptime(
            timestamp_str, LOAN_ID_TIMESTAMP_FORMAT
        )

        assert parsed_date.date() == datetime.now(tz=UTC).date()


def test_fields_match_product(credit_product_factory) -> None:
    """Корректная работа функции _build_history_record."""
    product = credit_product_factory(
        name=MICRO_LOAN, max_amount=50_000, term_days=30
    )

    history_record = _build_history_record(PHONE, product)

    assert history_record.product_name == MICRO_LOAN
    assert history_record.amount == 50_000
    assert history_record.term_days == 30
    assert history_record.status == OPEN
    assert history_record.close_date is None
    assert history_record.issue_date == datetime.now(tz=UTC).date()
    assert re.match(LOAN_ID_PATTERN, history_record.loan_id)


class TestReceiveCreditClient:
    """Корректная работа функции _receive_credit_client."""

    @pytest.mark.asyncio
    async def mock_service_returns_client(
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

        result = await _receive_credit_client(client, PHONE)

        assert result is expected_user_data

    @pytest.mark.asyncio
    async def test_returns_404(self) -> None:
        """data-service возвращает None, ошибка 404."""
        client = MagicMock(spec=DataServiceClient)
        client.get_user_data = AsyncMock(return_value=None)

        with pytest.raises(HTTPException) as exc:
            await _receive_credit_client(client, PHONE)

        assert exc.value.status_code == status.HTTP_404_NOT_FOUND

    @pytest.mark.asyncio
    async def test_returns_502_on_data_service(self) -> None:
        """data-service недоступен, ошибка 502."""
        client = MagicMock(spec=DataServiceClient)
        client.get_user_data = AsyncMock(
            side_effect=DataServiceError("Сервис данных недоступен.")
        )

        with pytest.raises(HTTPException) as exc:
            await _receive_credit_client(client, PHONE)

        assert exc.value.status_code == status.HTTP_502_BAD_GATEWAY


class TestSaveUserData:
    """Корректная работа функции _save_user_data."""

    @pytest.mark.asyncio
    async def test_success(
        self,
        data_service_profile_factory,
    ) -> None:
        """Успешное выполнение put-запроса."""
        client = MagicMock(spec=DataServiceClient)
        client.put_user_data = AsyncMock(return_value=None)
        request_data = UserDataRequest(
            phone=PHONE,
            profile=data_service_profile_factory(),
        )

        await _save_user_data(client, request_data, client_type=PIONEER)

        client.put_user_data.assert_awaited_once_with(request_data)

    @pytest.mark.asyncio
    async def test_returns_502(
        self,
        data_service_profile_factory,
    ) -> None:
        """data-service недоступен, ошибка 502."""
        client = MagicMock(spec=DataServiceClient)
        client.put_user_data = AsyncMock(
            side_effect=DataServiceError("Сервис данных недоступен.")
        )
        request_data = UserDataRequest(
            phone=PHONE,
            profile=data_service_profile_factory(),
        )

        with pytest.raises(HTTPException) as exc:
            await _save_user_data(
                client, request_data, client_type=PIONEER
            )

        assert exc.value.status_code == status.HTTP_502_BAD_GATEWAY


class TestPioneerScoringProcess:
    """Корректная работа pioneer_scoring_process."""

    @pytest.mark.asyncio
    async def test_accepted_contain_profile_and_loan(
        self,
        user_data_factory,
        credit_product_factory,
    ) -> None:
        """При ACCEPTED PUT-запрос содержит профиль и запись займа."""
        mock = DataServiceMock()
        client = make_client(mock)
        product = credit_product_factory(
            name=MICRO_LOAN, max_amount=30_000, term_days=30
        )
        request = PioneerScoringRequest(
            user_data=user_data_factory(),
            products=[product],
        )

        response = await pioneer_scoring_process(request, client)
        payload = mock.put_calls[0]

        assert response.decision == ACCEPTED
        assert response.product == product
        assert len(mock.put_calls) == 1
        assert payload["phone"] == PHONE
        assert "phone" not in payload["profile"]
        assert payload["profile"]["age"] == 28
        assert payload["profile"]["monthly_income"] == 45_000
        assert payload["loan_entry"]["product_name"] == MICRO_LOAN
        assert payload["loan_entry"]["amount"] == 30_000
        assert payload["loan_entry"]["term_days"] == 30
        assert payload["loan_entry"]["status"] == OPEN
        assert "close_date" not in payload["loan_entry"]
        assert re.match(LOAN_ID_PATTERN, payload["loan_entry"]["loan_id"])
        assert mock.get_user(PHONE) is not None

    @pytest.mark.asyncio
    async def test_rejected_does_not_call_put(
        self,
        user_data_factory,
        credit_product_factory,
    ) -> None:
        """При REJECTED PUT-запрос не выполняется."""
        mock = DataServiceMock()
        client = make_client(mock)
        request = PioneerScoringRequest(
            user_data=user_data_factory(
                age=20,
                monthly_income=15_000,
                employment_type=FREELANCE,
                has_property=False,
            ),
            products=[credit_product_factory()],
        )

        response = await pioneer_scoring_process(request, client)

        assert response.decision == REJECTED
        assert response.product is None
        assert mock.put_calls == []

    @pytest.mark.asyncio
    async def test_error_502_on_put(
        self,
        user_data_factory,
        credit_product_factory,
    ) -> None:
        """Ошибка 502 на PUT-запросе."""
        mock = DataServiceMock()
        mock.fail_put(times=2)
        client = make_client(mock)
        request = PioneerScoringRequest(
            user_data=user_data_factory(),
            products=[credit_product_factory()],
        )

        with pytest.raises(HTTPException) as exc:
            await pioneer_scoring_process(request, client)

        assert exc.value.status_code == status.HTTP_502_BAD_GATEWAY


class TestRepeaterScoringProcess:
    """Корректная работа repeater_scoring_process."""

    @pytest.mark.asyncio
    async def test_accepted_contain_only_loan(
        self,
        data_service_profile_factory,
        credit_product_factory,
    ) -> None:
        """При ACCEPTED PUT-запрос содержит запись займа."""
        mock = DataServiceMock()
        seed_user(mock, data_service_profile_factory)
        client = make_client(mock)
        product = credit_product_factory(
            name=PRIME_CREDIT, max_amount=150_000, term_days=90
        )
        request = RepeaterScoringRequest(phone=PHONE, products=[product])

        response = await repeater_scoring_process(request, client)
        payload = mock.put_calls[0]

        assert response.decision == ACCEPTED
        assert response.product == product
        assert len(mock.put_calls) == 1
        assert payload["phone"] == PHONE
        assert "profile" not in payload
        assert payload["loan_entry"]["product_name"] == PRIME_CREDIT
        assert payload["loan_entry"]["amount"] == 150_000
        assert payload["loan_entry"]["status"] == OPEN
        assert re.match(LOAN_ID_PATTERN, payload["loan_entry"]["loan_id"])

    @pytest.mark.asyncio
    async def test_rejected_not_call_put(
        self,
        data_service_profile_factory,
        credit_product_factory,
    ) -> None:
        """При REJECTED PUT-запрос не выполняется."""
        mock = DataServiceMock()
        seed_user(
            mock,
            lambda: data_service_profile_factory(
                age=20,
                monthly_income=15_000,
                employment_type=FREELANCE,
                has_property=False,
            ),
        )
        client = make_client(mock)
        request = RepeaterScoringRequest(
            phone=PHONE,
            products=[credit_product_factory(name=PRIME_CREDIT)],
        )

        response = await repeater_scoring_process(request, client)

        assert response.decision == REJECTED
        assert response.product is None
        assert mock.put_calls == []

    @pytest.mark.asyncio
    async def test_error_404_on_client(
        self,
        credit_product_factory,
    ) -> None:
        """Ошибка 404, если клиента нет, PUT не выполняется."""
        mock = DataServiceMock()
        client = make_client(mock)
        request = RepeaterScoringRequest(
            phone=PHONE,
            products=[credit_product_factory(name=PRIME_CREDIT)],
        )

        with pytest.raises(HTTPException) as exc:
            await repeater_scoring_process(request, client)

        assert exc.value.status_code == status.HTTP_404_NOT_FOUND
        assert mock.put_calls == []

    @pytest.mark.asyncio
    async def test_error_502_on_get(
        self,
        data_service_profile_factory,
        credit_product_factory,
    ) -> None:
        """Ошибка 502 на GET-запросе, PUT не выполняется."""
        mock = DataServiceMock()
        seed_user(mock, data_service_profile_factory)
        mock.fail_get(times=2)
        client = make_client(mock)
        request = RepeaterScoringRequest(
            phone=PHONE,
            products=[credit_product_factory(name=PRIME_CREDIT)],
        )

        with pytest.raises(HTTPException) as exc:
            await repeater_scoring_process(request, client)

        assert exc.value.status_code == status.HTTP_502_BAD_GATEWAY
        assert mock.put_calls == []

    @pytest.mark.asyncio
    async def test_error_502_on_put(
        self,
        data_service_profile_factory,
        credit_product_factory,
    ) -> None:
        """Ошибка 502 на PUT-запросе."""
        mock = DataServiceMock()
        seed_user(mock, data_service_profile_factory)
        mock.fail_put(times=2)
        client = make_client(mock)
        request = RepeaterScoringRequest(
            phone=PHONE,
            products=[
                credit_product_factory(
                    name=PRIME_CREDIT,
                    max_amount=150_000,
                    term_days=90,
                )
            ],
        )

        with pytest.raises(HTTPException) as exc:
            await repeater_scoring_process(request, client)

        assert exc.value.status_code == status.HTTP_502_BAD_GATEWAY
