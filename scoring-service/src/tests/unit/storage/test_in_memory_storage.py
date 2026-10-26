from datetime import UTC, datetime

import pytest

from app.constants import OPEN, LOYALTY_LOAN
from app.schemas.credit_history import CreditHistory
from app.storage.in_memory_storage import InMemoryStorage, build_history_record


@pytest.fixture
def storage() -> InMemoryStorage:
    """Новый экземпляр InMemoryStorage для каждого теста."""
    return InMemoryStorage()


class TestSaveClient:
    """Корректная работа метода save_or_update_client."""

    @pytest.mark.asyncio
    async def test_save_and_get_client(
        self, storage: InMemoryStorage, user_data_factory
    ) -> None:
        """Корректное сохранение клиента и извлечение по phone."""
        phone = "79123456789"
        user_data = user_data_factory(phone=phone)

        await storage.save_or_update_client(user_data)
        client = await storage.get_client(phone)

        assert client is not None
        assert client.user_data.phone == phone

    @pytest.mark.asyncio
    async def test_get_missing_client(self, storage: InMemoryStorage) -> None:
        """Извлечение несуществующего клиента."""
        assert await storage.get_client("70000000000") is None

    @pytest.mark.asyncio
    async def test_second_save_rewrites_profile(
        self, storage: InMemoryStorage, user_data_factory
    ) -> None:
        """Повторное сохранение перезаписывает данные клиента."""
        phone = "79123456789"

        await storage.save_or_update_client(
            user_data_factory(phone=phone, age=30)
        )
        await storage.save_or_update_client(
            user_data_factory(phone=phone, age=40)
        )
        client = await storage.get_client(phone)

        assert client is not None
        assert client.user_data.age == 40
        assert await storage.count_clients() == 1

    @pytest.mark.asyncio
    async def test_different_clients(
        self, storage: InMemoryStorage, user_data_factory
    ) -> None:
        """Метод не перезаписывают данные другого клиента."""
        await storage.save_or_update_client(
            user_data_factory(phone="79123456789")
        )
        await storage.save_or_update_client(
            user_data_factory(phone="79123456780")
        )

        assert await storage.count_clients() == 2


class TestAddHistory:
    """Корректная работа метода add_history."""

    @pytest.mark.asyncio
    async def test_add_history(
        self,
        storage: InMemoryStorage,
        user_data_factory,
        credit_history_factory,
    ) -> None:
        """Запись добавляется в историю клиента."""
        user_data = user_data_factory()
        phone = user_data.phone
        record = credit_history_factory()

        await storage.save_or_update_client(user_data)
        await storage.add_history(phone, record)
        client = await storage.get_client(phone)

        assert client is not None
        assert len(client.credit_history) == 1
        assert client.credit_history[0] == record

    @pytest.mark.asyncio
    async def test_second_save_not_rewrites_history(
        self,
        storage: InMemoryStorage,
        user_data_factory,
        credit_history_factory,
    ) -> None:
        """Записи не перезаписываются."""
        user_data = user_data_factory()
        phone = user_data.phone

        await storage.save_or_update_client(user_data)
        await storage.add_history(phone, credit_history_factory())
        await storage.add_history(phone, credit_history_factory())
        client = await storage.get_client(phone)

        assert client is not None
        assert len(client.credit_history) == 2

    @pytest.mark.asyncio
    async def test_none_client_raises_error(
        self, storage: InMemoryStorage, credit_history_factory
    ) -> None:
        """Если клиента нет - вызывается KeyError."""
        with pytest.raises(KeyError):
            await storage.add_history(
                "70000000000", credit_history_factory()
            )


@pytest.mark.asyncio
async def test_count_clients(storage: InMemoryStorage, user_data_factory) -> None:
    """Корректная работа метода count_clients."""
    initial_count_clients = await storage.count_clients()
    await storage.save_or_update_client(user_data_factory(phone="70000000000"))

    assert initial_count_clients == 0
    assert await storage.count_clients() == 1


@pytest.mark.asyncio
async def test_clear(storage: InMemoryStorage, user_data_factory) -> None:
    """Корректная работа метода clear."""
    await storage.save_or_update_client(user_data_factory())
    initial_count_clients = await storage.count_clients()
    await storage.clear()

    assert initial_count_clients == 1
    assert await storage.count_clients() == 0


@pytest.mark.asyncio
async def test_get_all_clients(
    storage: InMemoryStorage, user_data_factory
) -> None:
    """Корректная работа метода get_all_clients."""
    first_user_data = user_data_factory(phone="70000000000")
    second_user_data = user_data_factory(phone="70000000002")

    await storage.save_or_update_client(first_user_data)
    await storage.save_or_update_client(second_user_data)
    clients = await storage.get_all_clients()

    assert len(clients) == 2
    assert "70000000000" in clients
    assert "70000000002" in clients


@pytest.mark.asyncio
async def test_get_all_clients_returns_copy(
    storage: InMemoryStorage, user_data_factory
) -> None:
    """get_all_clients возвращает копию словаря."""
    await storage.save_or_update_client(user_data_factory())
    dict_copy = await storage.get_all_clients()
    dict_copy.clear()

    assert await storage.count_clients() == 1


def test_build_history_record(credit_product_factory) -> None:
    """Корректная работа ф-ии build_history_record."""
    credit_product = credit_product_factory(
        name=LOYALTY_LOAN,
        max_amount=50_000,
        term_days=30
    )

    record = build_history_record(credit_product)

    assert isinstance(record, CreditHistory)
    assert record.product_name == LOYALTY_LOAN
    assert record.amount == 50_000
    assert record.issue_date == datetime.now(tz=UTC).date()
    assert record.term_days == 30
    assert record.status == OPEN
    assert record.close_date is None
