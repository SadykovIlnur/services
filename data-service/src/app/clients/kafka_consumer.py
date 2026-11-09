import asyncio
from contextlib import suppress
import json
import logging

from aiokafka import AIOKafkaConsumer
from aiokafka.errors import KafkaConnectionError, KafkaError
from aiokafka.structs import ConsumerRecord, OffsetAndMetadata, TopicPartition
from pydantic import ValidationError

from app.config.config import KafkaConfig
from app.constants import (
    KAFKA_MESSAGE_VERSION,
    PIONEER_ACCEPTED,
    REPEATER_ACCEPTED,
    TIMESLEEP,
)
from app.schemas.kafka_message import KafkaMessage
from app.schemas.profile import Profile
from app.services.kafka_event_service import KafkaEventService


logger = logging.getLogger(__name__)


class KafkaConsumerClient:
    """Асинхронный Kafka-consumer-клиент."""

    def __init__(
        self, config: KafkaConfig, storage: KafkaEventService
    ) -> None:
        self._config = config
        self._storage = storage
        self._consumer: AIOKafkaConsumer | None = None
        self._consume_task: asyncio.Task[None] | None = None

    async def start(self) -> None:
        """Подключается к Kafka, запуская consumer в backgroung task."""
        if self._consumer is not None:
            raise RuntimeError("Kafka consumer уже запущен.")
        self._consumer = AIOKafkaConsumer(
            self._config.topic,
            bootstrap_servers=self._config.bootstrap_servers,
            group_id=self._config.group_id,
            enable_auto_commit=False,
            auto_offset_reset="earliest",
        )
        try:
            await self._consumer.start()
        except KafkaConnectionError as exception:
            logger.error(
                "Error connecting to Kafka: topic=%s group_id=%s error=%s",
                self._config.topic,
                self._config.group_id,
                exception,
            )
            raise
        logger.info(
            "Kafka consumer started: topic=%s group_id=%s",
            self._config.topic,
            self._config.group_id,
        )
        self._consume_task = asyncio.create_task(
            self._consume(), name="scoring-results-consumer"
        )

    async def stop(self) -> None:
        """Остановка консюмера и фоновой задачи."""
        if self._consume_task is not None:
            self._consume_task.cancel()
            with suppress(asyncio.CancelledError):
                await self._consume_task
            self._consume_task = None
        if self._consumer is not None:
            await self._consumer.stop()
            self._consumer = None

    async def _consume(self) -> None:
        """Полный цикл: читает сообщение, обрабатывает(_process_message),"""
        """ коммитит(_commit)."""
        if self._consumer is None:
            raise RuntimeError("Kafka consumer не запущен.")
        async for message in self._consumer:
            topic_partition = TopicPartition(message.topic, message.partition)
            try:
                await self._process_message(message.value)
            except Exception:
                logger.exception(
                    "Ошибка обработки сообщения Kafka: "
                    "timestamp=%s topic=%s partition=%s offset=%s value=%s",
                    message.timestamp,
                    message.topic,
                    message.partition,
                    message.offset,
                    message.value,
                )
                await self._consumer.seek(topic_partition, message.offset)
                await asyncio.sleep(TIMESLEEP)
                continue
            await self._commit(message, topic_partition)

    async def _commit(
        self,
        message: ConsumerRecord[bytes, bytes],
        topic_partition: TopicPartition,
    ) -> None:
        """Коммит оффсета."""
        if self._consumer is None:
            raise RuntimeError("Kafka consumer не запущен.")
        try:
            await self._consumer.commit(
                {topic_partition: OffsetAndMetadata(message.offset + 1, "")}
            )
        except KafkaError as exception:
            logger.error(
                "Ошибка коммита оффсета: topic=%s partition=%d "
                "offset=%d error=%s",
                message.topic,
                message.partition,
                message.offset,
                exception,
            )
            raise

    async def _process_message(self, value: bytes) -> None:
        """
        Обработка сообщения: парсинг и валидация(_parse_message),
        получение profile(_get_profile), добавление записи в хранилище.
        """
        message = self._parse_message(value)
        if message is None:
            return

        logger.info(
            "Получено сообщение из Kafka: phone=%s event=%s loan_id=%s",
            message.phone,
            message.event,
            message.history_entry.loan_id,
        )

        profile, should_skip = self._get_profile(message)
        if should_skip:
            return

        try:
            add_record = await self._storage.make_kafka_message_event(
                phone=message.phone,
                profile=profile,
                loan_entry=message.history_entry,
            )
        except KeyError:
            logger.warning(
                "Профиль клиента не найден, событие пропущено "
                "(phone=%s event=%s)",
                message.phone,
                message.event,
            )
            return
        if not add_record:
            logger.info(
                "Запись займа уже существует, повторное событие пропущено "
                "phone=%s loan_id=%s",
                message.phone,
                message.history_entry.loan_id,
            )
            return

        logger.info(
            "Message processed: phone=%s event=%s loan_id=%s",
            message.phone,
            message.event,
            message.history_entry.loan_id,
        )

    def _parse_message(self, value: bytes) -> KafkaMessage | None:
        """Парсинг и валидация сообщения из Kafka.
        Возвращает None, если сообщение нужно пропустить.
        """
        try:
            raw_message = json.loads(value)
        except (json.JSONDecodeError, UnicodeDecodeError) as exception:
            logger.warning(
                "Пропущено необрабатываемое сообщение: %s", exception
            )
            return None

        if (
            not isinstance(raw_message, dict)
            or raw_message.get("version") != KAFKA_MESSAGE_VERSION
        ):
            logger.warning(
                "Пропущено сообщение с неизвестной версией схемы: version=%r",
                (
                    raw_message.get("version")
                    if isinstance(raw_message, dict)
                    else None
                ),
            )
            return None

        try:
            return KafkaMessage.model_validate(raw_message)
        except ValidationError as validation_error:
            logger.warning(
                "Пропущено невалидное сообщение: %s", validation_error
            )
            return None

    def _get_profile(
        self, message: KafkaMessage
    ) -> tuple[Profile | None, bool]:
        """Извлечение profile в зависимости от типа события.
        Возвращает:
            - (profile, False) для PIONEER_ACCEPTED;
            - (None, False)    для REPEATER_ACCEPTED (profile игнорируется);
            - (None, True)     если сообщение не обрабатывается.
        """
        if message.event == PIONEER_ACCEPTED:
            if message.profile is None:
                logger.warning(
                    "Пропущено сообщение 'pioneer_accepted' без profile "
                    "(phone=%s)",
                    message.phone,
                )
                return None, True
            return message.profile, False

        if message.event == REPEATER_ACCEPTED and message.profile is not None:
            logger.warning(
                "Поле profile 'repeater_accepted' — игнорируется (phone=%s)",
                message.phone,
            )
        return None, False
