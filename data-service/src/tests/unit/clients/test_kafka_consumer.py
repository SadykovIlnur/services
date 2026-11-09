import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from aiokafka.errors import KafkaConnectionError, KafkaError
from aiokafka.structs import TopicPartition

from app.clients.kafka_consumer import KafkaConsumerClient
from app.constants import KAFKA_MESSAGE_VERSION, REPEATER_ACCEPTED
from tests.constants import PHONE, VALID_LOAN_ID
from tests.unit.clients.helpers import FakeConsumer, encode


@pytest.mark.asyncio
class TestStartStop:
    """Корректная работа методов start/stop."""

    async def test_start(
        self, consumer_client: KafkaConsumerClient
    ) -> None:
        """start запускает consumer и фоновую задачу."""
        fake_consumer = FakeConsumer()

        with patch(
            "app.clients.kafka_consumer.AIOKafkaConsumer",
            return_value=fake_consumer,
        ):
            await consumer_client.start()
        fake_consumer.start.assert_awaited_once()

        assert consumer_client._consume_task is not None

    async def test_stop(
        self, consumer_client: KafkaConsumerClient
    ) -> None:
        """stop гасит consumer и фоновую задачу."""
        fake_consumer = FakeConsumer()

        with patch(
            "app.clients.kafka_consumer.AIOKafkaConsumer",
            return_value=fake_consumer,
        ):
            await consumer_client.start()
        await consumer_client.stop()
        fake_consumer.stop.assert_awaited_once()

        assert consumer_client._consumer is None
        assert consumer_client._consume_task is None

    async def test_stop_without_start(
        self, consumer_client: KafkaConsumerClient
    ) -> None:
        """stop без start."""
        await consumer_client.stop()

        assert consumer_client._consumer is None
        assert consumer_client._consume_task is None

    async def test_start_failure_keeps_consumer_for_stop(
        self, consumer_client: KafkaConsumerClient
    ) -> None:
        """KafkaConnectionError при start, consumer остаётся."""
        fake_consumer = FakeConsumer()
        fake_consumer.start = AsyncMock(
            side_effect=KafkaConnectionError("KafkaConnectionError")
        )

        with patch(
            "app.clients.kafka_consumer.AIOKafkaConsumer",
            return_value=fake_consumer,
        ):
            with pytest.raises(KafkaConnectionError):
                await consumer_client.start()

        assert consumer_client._consumer is fake_consumer
        assert consumer_client._consume_task is None
        await consumer_client.stop()
        fake_consumer.stop.assert_awaited_once()
        assert consumer_client._consumer is None


class TestGetProfile:
    """Корректная работа метода _get_profile."""

    def test_pioneer_with_profile(
        self,
        consumer_client: KafkaConsumerClient,
        kafka_message_factory,
        profile_factory,
    ) -> None:
        """- (profile, False) для PIONEER_ACCEPTED;."""
        message = kafka_message_factory(profile=profile_factory(age=50))

        profile, should_skip = consumer_client._get_profile(message)

        assert profile is not None
        assert profile.age == 50
        assert should_skip is False

    def test_pioneer_without_profile(
        self,
        consumer_client: KafkaConsumerClient,
        kafka_message_factory,
    ) -> None:
        """pioneer_accepted без profile
        - (None, True)     если сообщение не обрабатывается.
        """
        message = kafka_message_factory()

        profile, should_skip = consumer_client._get_profile(message)

        assert profile is None
        assert should_skip is True

    def test_repeater_without_profile(
        self,
        consumer_client: KafkaConsumerClient,
        kafka_message_factory,
    ) -> None:
        """- (None, False)    для REPEATER_ACCEPTED;."""
        message = kafka_message_factory(event=REPEATER_ACCEPTED, profile=None)

        profile, should_skip = consumer_client._get_profile(message)

        assert profile is None
        assert should_skip is False

    def test_repeater_with_profile(
        self,
        consumer_client: KafkaConsumerClient,
        kafka_message_factory,
        profile_factory,
    ) -> None:
        """- (None, False)    для REPEATER_ACCEPTED (profile игнорируется);"""
        message = kafka_message_factory(
            event=REPEATER_ACCEPTED, profile=profile_factory()
        )

        profile, should_skip = consumer_client._get_profile(message)

        assert profile is None
        assert should_skip is False


class TestParseMessage:
    """Корректная работа метода _parse_message."""

    def test_valid_message(
        self,
        consumer_client: KafkaConsumerClient,
        kafka_message_factory,
    ) -> None:
        """Валидное сообщение."""
        message = kafka_message_factory()

        raw_message = consumer_client._parse_message(encode(message))

        assert raw_message is not None
        assert raw_message.version == message.version
        assert raw_message.phone == message.phone
        assert raw_message.event == message.event
        assert (
            raw_message.history_entry.loan_id
            == message.history_entry.loan_id
        )

    def test_invalid_json(self, consumer_client: KafkaConsumerClient) -> None:
        """Невалидный JSON."""
        assert consumer_client._parse_message(b"message") is None

    def test_non_dict(self, consumer_client: KafkaConsumerClient) -> None:
        """JSON не-объект, а список."""
        assert consumer_client._parse_message(b'["message"]') is None

    def test_unknown_version(
        self,
        consumer_client: KafkaConsumerClient,
        kafka_message_factory,
    ) -> None:
        """Неизвестная версия схемы."""
        message = kafka_message_factory().model_dump(mode="json")
        message["version"] = KAFKA_MESSAGE_VERSION + 1
        raw_message = json.dumps(message).encode("utf-8")

        assert consumer_client._parse_message(raw_message) is None

    def test_missing_version(
        self,
        consumer_client: KafkaConsumerClient,
        kafka_message_factory,
    ) -> None:
        """Отсутствует version."""
        message = kafka_message_factory().model_dump(mode="json")
        message.pop("version")
        raw_message = json.dumps(message).encode("utf-8")

        assert consumer_client._parse_message(raw_message) is None

    def test_invalid_schema(
        self,
        consumer_client: KafkaConsumerClient,
        kafka_message_factory,
    ) -> None:
        """Невалидные данные."""
        message = kafka_message_factory().model_dump(mode="json")
        message["phone"] = "phone"
        raw = json.dumps(message).encode("utf-8")

        assert consumer_client._parse_message(raw) is None


@pytest.mark.asyncio
class TestProcessMessage:
    """Корректная работа метода _process_message."""

    async def test_pioneer_accepted_calls_storage(
        self,
        consumer_client: KafkaConsumerClient,
        kafka_event_service_mock: AsyncMock,
        kafka_message_factory,
        profile_factory,
    ) -> None:
        """pioneer_accepted вызывает storage с profile и loan_entry."""
        kafka_event_service_mock.make_kafka_message_event.return_value = True
        message = kafka_message_factory(profile=profile_factory())

        await consumer_client._process_message(encode(message))
        kafka_event_service_mock.make_kafka_message_event.assert_awaited_once()
        kwargs = (
            kafka_event_service_mock.make_kafka_message_event.await_args.kwargs
        )

        assert kwargs["phone"] == PHONE
        assert kwargs["profile"] is not None
        assert kwargs["loan_entry"].loan_id == VALID_LOAN_ID

    async def test_repeater_accepted_without_client(
        self,
        consumer_client: KafkaConsumerClient,
        kafka_event_service_mock: AsyncMock,
        kafka_message_factory,
    ) -> None:
        """repeater_accepted без клиента. KeyError от storage пропускается."""
        kafka_event_service_mock.make_kafka_message_event.side_effect = (
            KeyError()
        )
        message = kafka_message_factory(event=REPEATER_ACCEPTED, profile=None)

        await consumer_client._process_message(encode(message))
        kafka_event_service_mock.make_kafka_message_event.assert_awaited_once()
        kwargs = (
            kafka_event_service_mock.make_kafka_message_event.await_args.kwargs
        )

        assert kwargs["profile"] is None

    async def test_invalid_message_does_not_call_storage(
        self,
        consumer_client: KafkaConsumerClient,
        kafka_event_service_mock: AsyncMock,
    ) -> None:
        """Невалидное сообщение не доходит до storage."""
        await consumer_client._process_message(b"message")

        kafka_event_service_mock.make_kafka_message_event.assert_not_awaited()

    async def test_duplicate_loan_id_passed_through(
        self,
        consumer_client: KafkaConsumerClient,
        kafka_event_service_mock: AsyncMock,
        kafka_message_factory,
        profile_factory,
    ) -> None:
        """Сообщение с повторным loan_id.
        Storage возвращает False, consumer не падает."""
        kafka_event_service_mock.make_kafka_message_event.return_value = False
        message = encode(kafka_message_factory(profile=profile_factory()))

        await consumer_client._process_message(message)
        await consumer_client._process_message(message)

        assert (
            kafka_event_service_mock.make_kafka_message_event.await_count == 2
        )


@pytest.mark.asyncio
async def test_exception_on_procces_message(
    consumer_client: KafkaConsumerClient,
    kafka_message_factory,
) -> None:
    """
    Корректная работа метода _consume:
    ошибка _process_message, seek, sleep, следующее сообщение ок.
    """
    bad_message = MagicMock()
    bad_message.value = b"value"
    bad_message.topic = "topic"
    bad_message.partition = 0
    bad_message.offset = 5
    bad_message.timestamp = 0
    ok_message = MagicMock()
    ok_message.value = encode(kafka_message_factory())
    ok_message.topic = "topic"
    ok_message.partition = 0
    ok_message.offset = 6
    ok_message.timestamp = 0
    fake_consumer = FakeConsumer([bad_message, ok_message])
    process_mock = AsyncMock(side_effect=[Exception("Exception"), None])

    with patch(
        "app.clients.kafka_consumer.AIOKafkaConsumer",
        return_value=fake_consumer,
    ), patch.object(
        consumer_client, "_process_message", process_mock
    ), patch(
        "app.clients.kafka_consumer.asyncio.sleep",
        new=AsyncMock(),
    ):
        await consumer_client.start()
        assert consumer_client._consume_task is not None
        await consumer_client._consume_task
        await consumer_client.stop()
    fake_consumer.seek.assert_awaited_once()
    fake_consumer.commit.assert_awaited_once()

    assert process_mock.await_count == 2


@pytest.mark.asyncio
async def test_commit_raises_kafka_error(
    consumer_client: KafkaConsumerClient,
) -> None:
    """_commit прокидывает KafkaError из consumer.commit."""
    fake_consumer = FakeConsumer()
    fake_consumer.commit = AsyncMock(side_effect=KafkaError("KafkaError"))
    consumer_client._consumer = fake_consumer
    message = MagicMock()
    message.topic = "topic"
    message.partition = 0
    message.offset = 5
    message.timestamp = 0
    topic_partition = TopicPartition("topic", 0)

    with pytest.raises(KafkaError):
        await consumer_client._commit(message, topic_partition)
    fake_consumer.commit.assert_awaited_once()
