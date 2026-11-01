import re
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException, status

from app.clients.data_service import DataServiceClient
from app.constants import (
    KAFKA_MESSAGE_VERSION,
    LOAN_ID_PATTERN,
    LOAN_ID_TIMESTAMP_FORMAT,
    MICRO_LOAN,
    OPEN,
    PIONEER_ACCEPTED,
    REPEATER_ACCEPTED,
)
from app.exceptions.data_service_exceptions import DataServiceError
from app.schemas.data_service import UserDataResponse
from app.scoring.services import (
    _build_history_record,
    _build_kafka_message,
    _generate_loan_id,
    _receive_credit_client,
)
from tests.constants import PHONE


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


class TestBuildKafkaMessage:
    """Корректная работа функции _build_kafka_message."""

    def test_build_pioneer_message(
        self,
        credit_product_factory,
        data_service_profile_factory,
    ) -> None:
        """Создание сообщения для pioneer-клиента."""
        product = credit_product_factory(
            name=MICRO_LOAN, max_amount=50_000, term_days=30
        )
        profile = data_service_profile_factory()
        message = _build_kafka_message(
            phone=PHONE,
            event=PIONEER_ACCEPTED,
            product=product,
            profile=profile,
        )
        assert message.version == KAFKA_MESSAGE_VERSION
        assert message.occurred_at.tzinfo is not None
        assert message.occurred_at.utcoffset() == timedelta(0)
        assert message.phone == PHONE
        assert message.event == PIONEER_ACCEPTED
        assert message.profile == profile
        assert message.history_entry.product_name == MICRO_LOAN
        assert message.history_entry.amount == 50_000
        assert message.history_entry.term_days == 30
        assert message.history_entry.status == OPEN
        assert message.history_entry.close_date is None
        assert re.match(LOAN_ID_PATTERN, message.history_entry.loan_id)

    def test_build_repeater_message(self, credit_product_factory) -> None:
        """Создание сообщения для repeater-клиента."""
        product = credit_product_factory(
            name=MICRO_LOAN, max_amount=50_000, term_days=30
        )
        message = _build_kafka_message(
            phone=PHONE,
            event=REPEATER_ACCEPTED,
            product=product,
        )
        assert message.version == KAFKA_MESSAGE_VERSION
        assert message.occurred_at.tzinfo is not None
        assert message.occurred_at.utcoffset() == timedelta(0)
        assert message.phone == PHONE
        assert message.event == REPEATER_ACCEPTED
        assert message.profile is None
        assert message.history_entry.product_name == MICRO_LOAN
        assert message.history_entry.amount == 50_000
        assert message.history_entry.term_days == 30
        assert message.history_entry.status == OPEN
        assert message.history_entry.close_date is None
        assert re.match(LOAN_ID_PATTERN, message.history_entry.loan_id)
