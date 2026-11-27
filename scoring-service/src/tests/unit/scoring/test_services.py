import re
from datetime import UTC, datetime, timedelta

import pytest
from fastapi import HTTPException, status
from unittest.mock import AsyncMock, MagicMock

from app.clients.data_service import DataServiceClient
from app.constants import (
    ACCEPTED,
    ANTIFRAUD_PASSED,
    ANTIFRAUD_REJECTED,
    FREELANCE,
    KAFKA_MESSAGE_VERSION,
    LOAN_ID_PATTERN,
    LOAN_ID_TIMESTAMP_FORMAT,
    LOYALTY_LOAN,
    MICRO_LOAN,
    OPEN,
    PIONEER,
    PIONEER_ACCEPTED,
    REJECTED,
    REPEATER_ACCEPTED,
)
from app.exceptions.antifraud_service_exceptions import AntifraudServiceError
from app.exceptions.data_service_exceptions import DataServiceError
from app.schemas.antifraud_service import AntifraudResponse
from app.schemas.data_service import UserDataResponse
from app.schemas.scoring import PioneerScoringRequest, RepeaterScoringRequest
from app.scoring.services import (
    _antifraud_check,
    _build_history_record,
    _build_kafka_message,
    _generate_loan_id,
    _receive_credit_client,
    pioneer_scoring_process,
    repeater_scoring_process,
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
    async def test_service_returns_client(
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

        with pytest.raises(HTTPException) as exception:
            await _receive_credit_client(client, PHONE)

        assert exception.value.status_code == status.HTTP_404_NOT_FOUND

    @pytest.mark.asyncio
    async def test_returns_502_on_data_service(self) -> None:
        """data-service недоступен, ошибка 502."""
        client = MagicMock(spec=DataServiceClient)
        client.get_user_data = AsyncMock(
            side_effect=DataServiceError("Сервис данных недоступен.")
        )

        with pytest.raises(HTTPException) as exception:
            await _receive_credit_client(client, PHONE)

        assert exception.value.status_code == status.HTTP_502_BAD_GATEWAY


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


class TestAntifraudCheck:
    """Корректная работа функции _antifraud_check."""

    @pytest.mark.asyncio
    async def test_antifraud_service_returns_passed(self) -> None:
        """antifraud-service вернул passed -> True."""

        async def request() -> AntifraudResponse:
            return AntifraudResponse(decision=ANTIFRAUD_PASSED, reasons=[])

        check_result = await _antifraud_check(
            phone=PHONE, flow_type=PIONEER, request=request
        )

        assert check_result is True

    @pytest.mark.asyncio
    async def test_antifraud_service_returns_rejected(self) -> None:
        """antifraud-service вернул rejected -> False."""

        async def request() -> AntifraudResponse:
            return AntifraudResponse(decision=ANTIFRAUD_REJECTED, reasons=[])

        check_result = await _antifraud_check(
            phone=PHONE, flow_type=PIONEER, request=request
        )

        assert check_result is False

    @pytest.mark.asyncio
    async def test_error_502(self) -> None:
        """Ошибка antifraud-сервиса -> HTTPException 502."""

        async def request() -> AntifraudResponse:
            raise AntifraudServiceError("error")

        with pytest.raises(HTTPException) as exception:
            await _antifraud_check(
                phone=PHONE, flow_type=PIONEER, request=request
            )

        assert exception.value.status_code == status.HTTP_502_BAD_GATEWAY


class TestPioneerScoringProcess:
    """Корректная работа функции pioneer_scoring_process."""

    @pytest.mark.asyncio
    async def test_accepted_in_scoring_full_pipeline(
        self,
        user_data_factory,
        credit_product_factory,
        mock_antifraud_service_client,
        mock_kafka_producer,
    ) -> None:
        """antifraud-service вернул passed, скоринг, Kafka."""
        request = PioneerScoringRequest(
            user_data=user_data_factory(),
            products=[credit_product_factory(name=MICRO_LOAN)],
        )

        response = await pioneer_scoring_process(
            request, mock_kafka_producer, mock_antifraud_service_client
        )
        _, message = mock_kafka_producer.send.await_args.args

        mock_antifraud_service_client.check_pioneer.assert_awaited_once()
        mock_kafka_producer.send.assert_awaited_once()
        assert response.decision == ACCEPTED
        assert message.event == PIONEER_ACCEPTED
        assert message.profile is not None

    @pytest.mark.asyncio
    async def test_rejected_when_antifraud_rejects(
        self,
        user_data_factory,
        credit_product_factory,
        mock_antifraud_service_client,
        mock_kafka_producer,
    ) -> None:
        """
        antifraud-service вернул rejected, скоринг не выполняется,
        Kafka не вызывается.
        """
        mock_antifraud_service_client.check_pioneer = AsyncMock(
            return_value=AntifraudResponse(
                decision=ANTIFRAUD_REJECTED, reasons=["antifraud_rejected"]
            )
        )
        request = PioneerScoringRequest(
            user_data=user_data_factory(),
            products=[credit_product_factory()],
        )
        response = await pioneer_scoring_process(
            request, mock_kafka_producer, mock_antifraud_service_client
        )

        assert response.decision == REJECTED
        assert response.product is None
        mock_kafka_producer.send.assert_not_called()

    @pytest.mark.asyncio
    async def test_rejected_by_scoring(
        self,
        user_data_factory,
        credit_product_factory,
        mock_antifraud_service_client,
        mock_kafka_producer,
    ) -> None:
        """
        antifraud-service вернул passed, скоринг вернул rejected,
        Kafka не вызывается.
        """
        request = PioneerScoringRequest(
            user_data=user_data_factory(
                age=18,
                monthly_income=10_000,
                employment_type=FREELANCE,
                has_property=False,
            ),
            products=[credit_product_factory(name=MICRO_LOAN)],
        )

        response = await pioneer_scoring_process(
            request, mock_kafka_producer, mock_antifraud_service_client
        )

        assert response.decision == REJECTED
        assert response.product is None
        mock_antifraud_service_client.check_pioneer.assert_awaited_once()
        mock_kafka_producer.send.assert_not_called()

    @pytest.mark.asyncio
    async def test_antifraud_error_502(
        self,
        user_data_factory,
        credit_product_factory,
        mock_antifraud_service_client,
        mock_kafka_producer,
    ) -> None:
        """Ошибка 502 в antifraud-service, Kafka не вызывается."""
        mock_antifraud_service_client.check_pioneer = AsyncMock(
            side_effect=AntifraudServiceError("AntifraudServiceError")
        )
        request = PioneerScoringRequest(
            user_data=user_data_factory(),
            products=[credit_product_factory()],
        )

        with pytest.raises(HTTPException) as exception:
            await pioneer_scoring_process(
                request, mock_kafka_producer, mock_antifraud_service_client
            )

        assert exception.value.status_code == status.HTTP_502_BAD_GATEWAY
        mock_kafka_producer.send.assert_not_called()


class TestRepeaterScoringProcess:
    """Корректная работа функции repeater_scoring_process."""

    @pytest.mark.asyncio
    async def test_accepted_in_scoring_full_pipeline(
        self,
        user_data_factory,
        credit_product_factory,
        credit_history_factory,
        data_service_profile_factory,
        mock_antifraud_service_client,
        mock_data_service_client,
        mock_kafka_producer,
    ) -> None:
        """antifraud-service вернул passed, data-service, скоринг, Kafka."""
        mock_data_service_client.get_user_data = AsyncMock(
            return_value=UserDataResponse(
                phone=PHONE,
                profile=data_service_profile_factory(),
                history=[credit_history_factory(amount=150_000)],
            )
        )
        request = RepeaterScoringRequest(
            user_data=user_data_factory(
                age=28,
                monthly_income=50_000,
            ),
            products=[credit_product_factory(name=LOYALTY_LOAN)],
        )

        response = await repeater_scoring_process(
            request,
            mock_data_service_client,
            mock_kafka_producer,
            mock_antifraud_service_client,
        )
        _, message = mock_kafka_producer.send.await_args.args

        mock_data_service_client.get_user_data.assert_awaited_once_with(
            PHONE
        )
        mock_kafka_producer.send.assert_awaited_once()
        assert response.decision == ACCEPTED
        assert message.event == REPEATER_ACCEPTED
        assert message.profile is None

    @pytest.mark.asyncio
    async def test_rejected_when_antifraud_rejects(
        self,
        user_data_factory,
        credit_product_factory,
        mock_antifraud_service_client,
        mock_data_service_client,
        mock_kafka_producer,
    ) -> None:
        """
        antifraud-service вернул rejected, скоринг не выполняется,
        data-service и Kafka не вызывается.
        """
        mock_antifraud_service_client.check_repeater = AsyncMock(
            return_value=AntifraudResponse(
                decision=ANTIFRAUD_REJECTED, reasons=["antifraud_rejected"]
            )
        )
        request = RepeaterScoringRequest(
            user_data=user_data_factory(),
            products=[credit_product_factory()],
        )

        response = await repeater_scoring_process(
            request,
            mock_data_service_client,
            mock_kafka_producer,
            mock_antifraud_service_client,
        )

        assert response.decision == REJECTED
        assert response.product is None
        mock_data_service_client.get_user_data.assert_not_called()
        mock_kafka_producer.send.assert_not_called()

    @pytest.mark.asyncio
    async def test_rejected_by_scoring(
        self,
        user_data_factory,
        credit_product_factory,
        data_service_profile_factory,
        mock_antifraud_service_client,
        mock_data_service_client,
        mock_kafka_producer,
    ) -> None:
        """
        antifraud-service вернул passed, скоринг вернул rejected,
        Kafka не вызывается.
        """
        mock_data_service_client.get_user_data = AsyncMock(
            return_value=UserDataResponse(
                phone=PHONE,
                profile=data_service_profile_factory(
                    age=18,
                    monthly_income=10_000,
                    employment_type=FREELANCE,
                    has_property=False,
                ),
                history=[],
            )
        )
        request = RepeaterScoringRequest(
            user_data=user_data_factory(
                age=18,
                monthly_income=10_000,
                employment_type=FREELANCE,
                has_property=False,
            ),
            products=[credit_product_factory(name=LOYALTY_LOAN)],
        )

        response = await repeater_scoring_process(
            request,
            mock_data_service_client,
            mock_kafka_producer,
            mock_antifraud_service_client,
        )

        assert response.decision == REJECTED
        assert response.product is None
        mock_antifraud_service_client.check_repeater.assert_awaited_once()
        mock_data_service_client.get_user_data.assert_awaited_once_with(
            PHONE
        )
        mock_kafka_producer.send.assert_not_called()

    @pytest.mark.asyncio
    async def test_data_service_error_404(
        self,
        user_data_factory,
        credit_product_factory,
        mock_antifraud_service_client,
        mock_data_service_client,
        mock_kafka_producer,
    ) -> None:
        """data-service вернул None, ошибка 404."""
        mock_data_service_client.get_user_data = AsyncMock(
            return_value=None
        )
        request = RepeaterScoringRequest(
            user_data=user_data_factory(),
            products=[credit_product_factory()],
        )

        with pytest.raises(HTTPException) as exception:
            await repeater_scoring_process(
                request,
                mock_data_service_client,
                mock_kafka_producer,
                mock_antifraud_service_client,
            )

        assert exception.value.status_code == status.HTTP_404_NOT_FOUND
        mock_kafka_producer.send.assert_not_called()

    @pytest.mark.asyncio
    async def test_antifraud_error_502(
        self,
        user_data_factory,
        credit_product_factory,
        mock_antifraud_service_client,
        mock_data_service_client,
        mock_kafka_producer,
    ) -> None:
        """
        Ошибка 502 в antifraud-service, data-service и Kafka не вызывается.

        """
        mock_antifraud_service_client.check_repeater = AsyncMock(
            side_effect=AntifraudServiceError("unavailable")
        )
        request = RepeaterScoringRequest(
            user_data=user_data_factory(),
            products=[credit_product_factory(name=LOYALTY_LOAN)],
        )

        with pytest.raises(HTTPException) as exception:
            await repeater_scoring_process(
                request,
                mock_data_service_client,
                mock_kafka_producer,
                mock_antifraud_service_client,
            )

        assert exception.value.status_code == status.HTTP_502_BAD_GATEWAY
        mock_antifraud_service_client.check_repeater.assert_awaited_once()
        mock_data_service_client.get_user_data.assert_not_called()
        mock_kafka_producer.send.assert_not_called()

    @pytest.mark.asyncio
    async def test_data_service_error_502(
        self,
        user_data_factory,
        credit_product_factory,
        mock_antifraud_service_client,
        mock_data_service_client,
        mock_kafka_producer,
    ) -> None:
        """Ошибка 502 в data-service, Kafka не вызывается."""
        mock_data_service_client.get_user_data = AsyncMock(
            side_effect=DataServiceError("DataServiceError")
        )
        request = RepeaterScoringRequest(
            user_data=user_data_factory(),
            products=[credit_product_factory()],
        )

        with pytest.raises(HTTPException) as exception:
            await repeater_scoring_process(
                request,
                mock_data_service_client,
                mock_kafka_producer,
                mock_antifraud_service_client,
            )

        assert exception.value.status_code == status.HTTP_502_BAD_GATEWAY
        mock_kafka_producer.send.assert_not_called()
