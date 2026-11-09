from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from tests.constants import PHONE


async def test_existing_client_repeater(
    service, session_mock, loan_history_factory
) -> None:
    """Существующий клиент + repeater: профиль не обновляется."""
    session_mock.get.return_value = MagicMock()
    loan = loan_history_factory()

    with patch(
        "app.services.kafka_event_service.update_profile",
        new=AsyncMock(),
    ) as update_profile_mock, patch(
        "app.services.kafka_event_service.add_loan_from_kafka_message",
        new=AsyncMock(return_value=True),
    ) as add_loan_mock:
        add_record = await service.make_kafka_message_event(
            phone=PHONE, profile=None, loan_entry=loan
        )

    assert add_record is True
    update_profile_mock.assert_not_called()
    add_loan_mock.assert_awaited_once_with(session_mock, PHONE, loan)


async def test_existing_client_pioneer(
    service, session_mock, profile_factory, loan_history_factory
) -> None:
    """Существующий клиент + pioneer: профиль обновляется."""
    existing = MagicMock()
    session_mock.get.return_value = existing
    profile = profile_factory()
    loan = loan_history_factory()

    with patch(
        "app.services.kafka_event_service.update_profile",
        new=AsyncMock(return_value=(existing, False)),
    ) as update_profile_mock, patch(
        "app.services.kafka_event_service.add_loan_from_kafka_message",
        new=AsyncMock(return_value=True),
    ):
        await service.make_kafka_message_event(
            phone=PHONE, profile=profile, loan_entry=loan
        )

    update_profile_mock.assert_awaited_once_with(
        session_mock, PHONE, existing, profile
    )


async def test_new_client_pioneer(
    service, session_mock, profile_factory, loan_history_factory
) -> None:
    """Новый клиент + pioneer: профиль создаётся с profile_model=None."""
    session_mock.get.return_value = None
    profile = profile_factory()
    loan = loan_history_factory()

    with patch(
        "app.services.kafka_event_service.update_profile",
        new=AsyncMock(return_value=(MagicMock(), True)),
    ) as update_profile_mock, patch(
        "app.services.kafka_event_service.add_loan_from_kafka_message",
        new=AsyncMock(return_value=True),
    ):
        add_record = await service.make_kafka_message_event(
            phone=PHONE, profile=profile, loan_entry=loan
        )

    assert add_record is True
    update_profile_mock.assert_awaited_once_with(
        session_mock, PHONE, None, profile
    )


async def test_missing_client_without_profile(
    service, session_mock, loan_history_factory
) -> None:
    """Нет клиента и profile is None."""
    session_mock.get.return_value = None
    loan = loan_history_factory()

    with pytest.raises(KeyError):
        await service.make_kafka_message_event(
            phone=PHONE, profile=None, loan_entry=loan
        )


async def test_duplicate_loan(
    service, session_mock, loan_history_factory
) -> None:
    """Повторный loan_id."""
    session_mock.get.return_value = MagicMock()
    loan = loan_history_factory()

    with patch(
        "app.services.kafka_event_service.add_loan_from_kafka_message",
        new=AsyncMock(return_value=False),
    ):
        add_record = await service.make_kafka_message_event(
            phone=PHONE, profile=None, loan_entry=loan
        )

    assert add_record is False
