import asyncio
from dataclasses import dataclass, field
from datetime import UTC, datetime

from app.constants import OPEN
from app.schemas.credit_client import UserData
from app.schemas.credit_history import CreditHistory
from app.schemas.product import CreditProduct


@dataclass
class ClientStorage:
    """Единица хранилища данных: профиль клиента и кредитная история."""

    user_data: UserData
    credit_history: list[CreditHistory] = field(default_factory=list)


class InMemoryStorage:
    """
    Асинхронное потокобезопасное in-memory хранилище данных
    профилей клиентов и кредитных историй.
    """

    def __init__(self) -> None:
        self._credit_client_base: dict[str, ClientStorage] = {}
        self._lock = asyncio.Lock()

    async def save_or_update_client(self, user_data: UserData) -> None:
        """Сохраняет/обновляет профиль клиента."""
        async with self._lock:
            existing_client = self._credit_client_base.get(user_data.phone)
            if existing_client is None:
                self._credit_client_base[user_data.phone] = ClientStorage(
                    user_data=user_data
                )
            else:
                existing_client.user_data = user_data

    async def add_history(
        self, phone: str, credit_history_record: CreditHistory
    ) -> None:
        """Добавляет запись в кредитную историю существующего клиента."""
        async with self._lock:
            credit_client = self._credit_client_base.get(phone)
            if credit_client is None:
                raise KeyError("Такого клиента не существует.")
            credit_client.credit_history.append(credit_history_record)

    async def get_client(self, phone: str) -> ClientStorage | None:
        """Возвращает клиента по номеру телефона."""
        async with self._lock:
            return self._credit_client_base.get(phone)

    async def get_all_clients(self) -> dict[str, ClientStorage]:
        """
        Возвращает всех клиентов, сохраненных в памяти (для debug-endpoint).
        """
        async with self._lock:
            return dict(self._credit_client_base)

    async def count_clients(self) -> int:
        """Возвращает кол-во клиентов, сохраненных в памяти."""
        async with self._lock:
            return len(self._credit_client_base)

    async def clear(self) -> None:
        """Очищает InMemoryStorage."""

        async with self._lock:
            self._credit_client_base.clear()


def build_history_record(credit_product: CreditProduct) -> CreditHistory:
    """Формирует запись кредитной истории по одобренному продукту."""
    return CreditHistory(
        product_name=credit_product.name,
        amount=credit_product.max_amount,
        issue_date=datetime.now(tz=UTC).date(),
        term_days=credit_product.term_days,
        status=OPEN,
        close_date=None,
    )


in_memory_storage = InMemoryStorage()
