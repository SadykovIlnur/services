import logging
from unittest.mock import AsyncMock

import pytest
from aiokafka.errors import KafkaConnectionError, KafkaError

from app.clients.kafka_producer import KafkaProducerClient
from app.config.config import KafkaConfig
from app.schemas.kafka_message import KafkaMessage
from tests.constants import PHONE


class TestStart:
    """Корректная работа метода start."""

    @pytest.mark.asyncio
    async def test_start_calls_producer_start(
        self,
        kafka_config: KafkaConfig,
        kafka_producer_mock: AsyncMock,
    ) -> None:
        """Start вызывает AIOKafkaProducer.start."""
        client = KafkaProducerClient(kafka_config)

        await client.start()

        kafka_producer_mock.start.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_start_reraises_kafka_error(
        self,
        kafka_config: KafkaConfig,
        kafka_producer_mock: AsyncMock,
    ) -> None:
        """Вызов ошибки KafkaConnectionError."""
        kafka_producer_mock.start.side_effect = KafkaConnectionError(
            "KafkaConnectionError"
        )
        client = KafkaProducerClient(kafka_config)

        with pytest.raises(KafkaConnectionError):
            await client.start()

    @pytest.mark.asyncio
    async def test_double_start(
        self,
        kafka_config: KafkaConfig,
        kafka_producer_mock: AsyncMock,
    ) -> None:
        """Повторный start запрещён."""
        client = KafkaProducerClient(kafka_config)

        await client.start()
        with pytest.raises(RuntimeError):
            await client.start()


@pytest.mark.asyncio
async def test_stop_calls_producer_stop(
    kafka_config: KafkaConfig,
    kafka_producer_mock: AsyncMock,
) -> None:
    """Корректная работа метода stop."""
    client = KafkaProducerClient(kafka_config)

    await client.start()
    await client.stop()

    kafka_producer_mock.stop.assert_awaited_once()


class TestSend:
    """Корректная работа метода send."""

    @pytest.mark.asyncio
    async def test_send_message_to_topic_with_phone_key(
        self,
        kafka_config: KafkaConfig,
        kafka_message: KafkaMessage,
        kafka_producer_mock: AsyncMock,
    ) -> None:
        """Сообщение уходит в топик с ключом phone."""
        client = KafkaProducerClient(kafka_config)

        await client.start()
        await client.send(PHONE, kafka_message)

        kafka_producer_mock.send_and_wait.assert_called_once_with(
            kafka_config.topic,
            key=PHONE.encode("utf-8"),
            value=kafka_message.model_dump_json().encode("utf-8"),
        )

    @pytest.mark.asyncio
    async def test_send_logs_kafka_error(
        self,
        kafka_config: KafkaConfig,
        kafka_message: KafkaMessage,
        kafka_producer_mock: AsyncMock,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """Ошибка KafkaError."""
        kafka_producer_mock.send_and_wait.side_effect = KafkaError("KafkaError")
        client = KafkaProducerClient(kafka_config)

        await client.start()
        with caplog.at_level(logging.ERROR):
            await client.send(PHONE, kafka_message)

        kafka_producer_mock.send_and_wait.assert_awaited_once()
        assert "Failed to send message" in caplog.text

    @pytest.mark.asyncio
    async def test_send_without_start(
        self,
        kafka_config: KafkaConfig,
        kafka_message: KafkaMessage,
        kafka_producer_mock: AsyncMock,
    ) -> None:
        """send без start запрещён."""
        client = KafkaProducerClient(kafka_config)

        with pytest.raises(RuntimeError):
            await client.send(PHONE, kafka_message)
