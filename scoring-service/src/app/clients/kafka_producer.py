import logging

from aiokafka import AIOKafkaProducer
from aiokafka.errors import KafkaConnectionError, KafkaError

from app.config.config import KafkaConfig
from app.constants import KAFKA_REQUEST_TIMEOUT_MS
from app.schemas.kafka_message import KafkaMessage


logger = logging.getLogger(__name__)


class KafkaProducerClient:
    """Асинхронный Kafka-producer-клиент."""

    def __init__(self, config: KafkaConfig) -> None:
        self._config = config
        self._producer: AIOKafkaProducer | None = None

    async def start(self) -> None:
        """Запускает соединение с Kafka."""
        if self._producer is not None:
            raise RuntimeError("Kafka producer уже запущен.")
        self._producer = AIOKafkaProducer(
            bootstrap_servers=self._config.bootstrap_servers,
            request_timeout_ms=KAFKA_REQUEST_TIMEOUT_MS,
        )
        try:
            await self._producer.start()
        except KafkaConnectionError as exception:
            logger.error("Error connecting to Kafka: %s", exception)
            raise
        logger.info("Kafka producer started")

    async def stop(self) -> None:
        """Close продюссера."""
        if self._producer is not None:
            await self._producer.stop()
            self._producer = None

    async def send(self, key: str, message: KafkaMessage) -> None:
        """Отправляет сообщение в топик. Ключ — телефон клиента."""
        if self._producer is None:
            raise RuntimeError("Kafka producer не запущен.")
        value = message.model_dump_json().encode("utf-8")
        try:
            await self._producer.send_and_wait(
                self._config.topic,
                key=key.encode("utf-8"),
                value=value,
            )
            logger.info(
                "Message sent to kafka: topic=%s key=%s event=%s",
                self._config.topic,
                key,
                message.event,
            )
        except KafkaError as exception:
            logger.error(
                "Failed to send message: topic=%s key=%s event=%s error=%s",
                self._config.topic,
                key,
                message.event,
                exception,
            )
