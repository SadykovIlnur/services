from collections.abc import AsyncIterator
from typing import Any
from unittest.mock import AsyncMock

from app.schemas.kafka_message import KafkaMessage


def encode(message: KafkaMessage) -> bytes:
    """Сериализует KafkaMessage в bytes."""
    return message.model_dump_json().encode("utf-8")


class FakeConsumer:
    """Фейковый AIOKafkaConsumer."""

    def __init__(self, records: list[Any] | None = None) -> None:
        self._records = list(records or [])
        self.start = AsyncMock()
        self.stop = AsyncMock()
        self.commit = AsyncMock()
        self.seek = AsyncMock()

    def __aiter__(self) -> AsyncIterator[Any]:
        return self._aiter()

    async def _aiter(self) -> AsyncIterator[Any]:
        for record in self._records:
            yield record
