import json
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from app.constants import (
    KAFKA_MESSAGE_VERSION,
    OPEN,
    PIONEER_ACCEPTED,
    REPEATER_ACCEPTED,
)
from app.schemas.kafka_message import KafkaMessage
from tests.constants import PHONE


def test_valid_pioneer_message(
    kafka_message_factory, data_service_profile_factory
) -> None:
    """Создание сообщения для pioneer-клиента."""
    profile = data_service_profile_factory()
    message = kafka_message_factory(profile=profile)
    assert message.version == KAFKA_MESSAGE_VERSION
    assert message.event == PIONEER_ACCEPTED
    assert message.phone == PHONE
    assert message.profile is not None
    assert message.profile == profile
    assert message.history_entry.status == OPEN


def test_valid_repeater_message(kafka_message_factory) -> None:
    """Создание сообщения для repeater-клиента."""
    message = kafka_message_factory(
        event=REPEATER_ACCEPTED, profile=None
    )
    assert message.event == REPEATER_ACCEPTED
    assert message.profile is None


def test_kafka_message_rejects_invalid_version_type(
    kafka_message_factory
) -> None:
    with pytest.raises(ValidationError):
        kafka_message_factory(version="one")


def test_kafka_message_rejects_invalid_event(kafka_message_factory) -> None:
    """Схема корректно обрабатывает невалидные данные (event)."""
    with pytest.raises(ValidationError):
        kafka_message_factory(event="event")


@pytest.mark.parametrize(
    "phone",
    [
        pytest.param({"phone": "7123456789"}, id="10_digits"),
        pytest.param({"phone": "712345678910"}, id="12_digits"),
        pytest.param({"phone": "99123456789"}, id="first_digit_not_7"),
        pytest.param({"phone": "7qwertyuiop"}, id="non_digits"),
        pytest.param({"phone": ""}, id="no_phone"),
        pytest.param({}, id="missing_field"),
    ],
)
def test_kafka_message_rejects_invalid_phone_data(
    kafka_message_factory, phone: str
) -> None:
    with pytest.raises(ValidationError):
        kafka_message_factory(phone=phone)


def test_missing_history_entry() -> None:
    """Отсутствует обязательное поле (history_entry)."""
    with pytest.raises(ValidationError):
        KafkaMessage(                       # type: ignore[call-arg]
            version=KAFKA_MESSAGE_VERSION,
            occurred_at=datetime.now(tz=UTC),
            phone=PHONE,
            event=PIONEER_ACCEPTED,
            profile=None,
        )


def test_schema_forbids_extra_field(kafka_message_factory) -> None:
    """Дополнительные поля запрещены."""
    with pytest.raises(ValidationError):
        kafka_message_factory(extra_field="extra_field")


def test_model_dump_json_contains_expected_fields(
    kafka_message_factory, data_service_profile_factory
) -> None:
    """model_dump_json имеет ожидаемые поля."""
    profile = data_service_profile_factory()
    message = kafka_message_factory(profile=profile)
    data = json.loads(message.model_dump_json())
    assert data["phone"] == PHONE
    assert data["event"] == PIONEER_ACCEPTED
    assert data["version"] == KAFKA_MESSAGE_VERSION
    assert data["profile"]["age"] == 28
    assert data["history_entry"]["status"] == "open"
