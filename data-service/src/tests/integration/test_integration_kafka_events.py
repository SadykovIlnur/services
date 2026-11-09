import asyncio

import pytest

from app.services.db_storage import db_storage
from app.services.kafka_event_service import KafkaEventService
from tests.constants import PHONE
from tests.integration.helpers import (
    _make_loan,
    make_loan_obj,
    make_profile_obj
)


async def test_pioneer_accepted_creates_new_client(
    kafka_event_service: KafkaEventService
) -> None:
    """pioneer_accepted с профилем создаёт клиента и займ."""
    phone = "79999999999"
    loan = _make_loan(f"loan_{phone}_20250101120000")

    new_client = await kafka_event_service.make_kafka_message_event(
        phone=phone,
        profile=make_profile_obj(age=25, monthly_income=50_000),
        loan_entry=loan,
    )
    storage = await db_storage.get_profile(phone)

    assert new_client is True
    assert storage is not None
    assert storage.profile.age == 25
    assert len(storage.history) == 1
    assert storage.profile.monthly_income == 50_000
    assert [history.loan_id for history in storage.history] == [loan.loan_id]


async def test_repeater_accepted_adds_loan(
    kafka_event_service: KafkaEventService, seed_storage
) -> None:
    """repeater_accepted без профиля добавляет запись."""
    loan_id = "loan_79111111111_20230115120000"
    new_loan_id = "loan_79111111111_20250101120000"
    await seed_storage([
        (
            PHONE,
            make_profile_obj(age=30, monthly_income=70_000),
            [make_loan_obj(loan_id)],
        ),
    ])

    new_record = await kafka_event_service.make_kafka_message_event(
        phone=PHONE,
        profile=None,
        loan_entry=make_loan_obj(new_loan_id),
    )
    storage = await db_storage.get_profile(PHONE)

    assert storage is not None
    assert new_record is True
    assert storage.profile.age == 30
    assert storage.profile.monthly_income == 70_000
    assert {history.loan_id for history in storage.history} == {
        loan_id, new_loan_id,
    }


async def test_unknown_client_without_profile(
    kafka_event_service: KafkaEventService
) -> None:
    """Неизвестный клиент без профиля; KeyError."""
    loan = make_loan_obj("loan_79999999999_20250101120000")

    with pytest.raises(KeyError):
        await kafka_event_service.make_kafka_message_event(
            phone="79999999999", profile=None, loan_entry=loan
        )


async def test_duplicate_loan_id_is_idempotent(
    kafka_event_service: KafkaEventService, seed_storage
) -> None:
    """Повторный loan_id; история не меняется."""
    loan_id = "loan_79111111111_20230115120000"
    await seed_storage([(PHONE, make_profile_obj(), [make_loan_obj(loan_id)])])

    new_record = await kafka_event_service.make_kafka_message_event(
        phone=PHONE,
        profile=None,
        loan_entry=make_loan_obj(loan_id),
    )
    storage = await db_storage.get_profile(PHONE)

    assert new_record is False
    assert storage is not None
    assert [history.loan_id for history in storage.history] == [loan_id]


async def test_pioneer_accepted_updates_profile_and_add_loan(
    kafka_event_service: KafkaEventService, seed_storage
) -> None:
    """pioneer_accepted обновляет профиль, добавляет запись."""
    loan_id = "loan_79111111111_20230115120000"
    new_loan_id = "loan_79111111111_20250101120000"
    await seed_storage([
        (
            PHONE,
            make_profile_obj(age=30, monthly_income=70_000),
            [make_loan_obj(loan_id)],
        ),
    ])

    new_record = await kafka_event_service.make_kafka_message_event(
        phone=PHONE,
        profile=make_profile_obj(age=99, monthly_income=120_000),
        loan_entry=make_loan_obj(new_loan_id),
    )
    storage = await db_storage.get_profile(PHONE)

    assert new_record is True
    assert storage is not None
    assert storage.profile.age == 99
    assert storage.profile.monthly_income == 120_000
    assert {history.loan_id for history in storage.history} == {
        loan_id, new_loan_id,
    }
