from datetime import timedelta

import pytest
from fastapi import HTTPException, status

from app.constants import CLOSED, OPEN
from app.schemas.loan_history import LoanRequestData
from tests.constants import PHONE, VALID_LOAN_ID


pytestmark = pytest.mark.asyncio


class TestGetAndSaveProfile:
    """Корректная работа метода get_profile и save_profiles."""

    async def test_save_and_get_profile(
        self, storage, profile_factory
    ) -> None:
        """Корректное сохранение профиля и извлечение по phone."""
        profile = profile_factory()

        await storage.save_profiles([(PHONE, profile, [])])
        stored = await storage.get_profile(PHONE)

        assert stored.profile == profile
        assert stored.history == []

    async def test_get_missing_profile(self, storage) -> None:
        """Извлечение несуществующего профиля. Возвращает ошибку 404."""
        with pytest.raises(HTTPException) as exception:
            await storage.get_profile(PHONE)

        assert exception.value.status_code == status.HTTP_404_NOT_FOUND

    async def test_save_new_profile(self, storage, profile_factory) -> None:
        """Сохранение нового профиля."""
        await storage.save_profiles([(PHONE, profile_factory(), [])])

        assert await storage.count_clients() == 1

    async def test_different_clients(self, storage, profile_factory) -> None:
        """Метод не перезаписывают данные другого клиента."""
        await storage.save_profiles([
            (PHONE, profile_factory(), []),
            ("79111111112", profile_factory(), []),
        ])

        assert await storage.count_clients() == 2

    async def test_second_save_rewrites_profile(
        self, storage, profile_factory
    ) -> None:
        """Повторное сохранение перезаписывает данные клиента."""
        await storage.save_profiles([(PHONE, profile_factory(age=30), [])])
        await storage.save_profiles([(PHONE, profile_factory(age=40), [])])
        profile = await storage.get_profile(PHONE)

        assert profile.profile.age == 40
        assert await storage.count_clients() == 1


class TestGetAllProfiles:
    """Корректная работа метода get_all_profiles."""

    async def test_get_all_clients(self, storage, profile_factory) -> None:
        """Корректная работа метода get_all_clients."""
        await storage.save_profiles([
            (PHONE, profile_factory(), []),
            ("79111111112", profile_factory(), []),
        ])
        all_profiles = await storage.get_all_profiles()

        assert len(all_profiles) == 2
        assert PHONE in all_profiles
        assert "79111111112" in all_profiles

    async def test_get_all_clients_returns_copy(
        self, storage, profile_factory
    ) -> None:
        """get_all_clients возвращает копию словаря."""
        await storage.save_profiles([(PHONE, profile_factory(), [])])
        dict_copy = await storage.get_all_profiles()
        dict_copy.clear()

        assert await storage.count_clients() == 1


async def test_count_clients(storage, profile_factory) -> None:
    """Корректная работа метода count_clients."""
    initial_count_clients = await storage.count_clients()

    await storage.save_profiles([(PHONE, profile_factory(), [])])
    assert initial_count_clients == 0
    assert await storage.count_clients() == 1


async def test_clear(storage, profile_factory) -> None:
    """Корректная работа метода clear."""
    await storage.save_profiles([(PHONE, profile_factory(), [])])
    initial_count_clients = await storage.count_clients()
    await storage.clear()

    assert initial_count_clients == 1
    assert await storage.count_clients() == 0
    with pytest.raises(HTTPException):
        await storage.get_profile(PHONE)


class TestUpdateProfileAndHistory:
    """Корректная работа метода upsert_user_data."""

    async def test_create_only_profile(self, storage, profile_factory) -> None:
        """Создание только профиля: флаг - True."""
        profile = profile_factory()

        created_new_profile = await storage.upsert_user_data(
                phone=PHONE, profile=profile, loan_entry=None
            )
        client_profile = await storage.get_profile(PHONE)

        assert created_new_profile is True
        assert client_profile.profile == profile
        assert client_profile.history == []

    async def test_update_existing_profile(
        self, storage, profile_factory
    ) -> None:
        """Обновление профиля: флаг - False."""
        await storage.save_profiles([(PHONE, profile_factory(age=25), [])])
        created_new_profile = await storage.upsert_user_data(
                phone=PHONE,
                profile=profile_factory(age=30),
                loan_entry=None,
            )
        client_profile = await storage.get_profile(PHONE)

        assert created_new_profile is False
        assert client_profile.profile.age == 30
        assert await storage.count_clients() == 1

    async def test_add_new_loan_record(
        self, storage, profile_factory, loan_history_factory
    ) -> None:
        """Добавление кредитной записи: флаг - False."""
        record = loan_history_factory()
        loan_record = LoanRequestData(**record.model_dump())

        await storage.save_profiles([(PHONE, profile_factory(), [])])
        created_new_profile = await storage.upsert_user_data(
                phone=PHONE,
                profile=None,
                loan_entry=loan_record,
            )
        client_profile = await storage.get_profile(PHONE)

        assert created_new_profile is False
        assert len(client_profile.history) == 1
        assert client_profile.history[0].loan_id == loan_record.loan_id

    async def test_create_profile_and_history(
        self, storage, profile_factory, loan_history_factory
    ) -> None:
        """Создание профиля и кредитной истории: флаг - True."""
        profile = profile_factory()
        record = loan_history_factory()
        loan_record = LoanRequestData(**record.model_dump())

        created_new_profile = (
            await storage.upsert_user_data(
                phone=PHONE,
                profile=profile,
                loan_entry=loan_record,
            )
        )
        client_profile = await storage.get_profile(PHONE)

        assert created_new_profile is True
        assert client_profile.profile == profile
        assert len(client_profile.history) == 1

    async def test_update_loan_entry_status(
        self, storage, profile_factory, loan_history_factory
    ) -> None:
        """Обновление кредитной записи (status)."""
        old_record = loan_history_factory(status=OPEN, close_date=None)
        new_close_date = old_record.issue_date + timedelta(days=90)

        await storage.save_profiles([(PHONE, profile_factory(), [old_record])])
        await storage.upsert_user_data(
            phone=PHONE,
            profile=None,
            loan_entry=LoanRequestData(
                loan_id=old_record.loan_id,
                status=CLOSED,
                close_date=new_close_date,
            ),
        )
        client_profile = await storage.get_profile(PHONE)

        assert len(client_profile.history) == 1
        assert client_profile.history[0].status == CLOSED
        assert client_profile.history[0].close_date == new_close_date

    async def test_update_loan_entry_close_date(
        self, storage, profile_factory, loan_history_factory
    ) -> None:
        """Обновление кредитной записи (close_date)."""
        old_record = loan_history_factory()
        new_close_date = old_record.issue_date + timedelta(days=120)

        await storage.save_profiles([(PHONE, profile_factory(), [old_record])])
        await storage.upsert_user_data(
            phone=PHONE,
            profile=None,
            loan_entry=LoanRequestData(
                loan_id=old_record.loan_id,
                close_date=new_close_date,
            ),
        )
        client_profile = await storage.get_profile(PHONE)

        assert client_profile.history[0].close_date == new_close_date
        assert client_profile.history[0].amount == old_record.amount
        assert (
            client_profile.history[0].product_name == old_record.product_name
        )
        assert client_profile.history[0].issue_date == old_record.issue_date
        assert client_profile.history[0].term_days == old_record.term_days

    async def test_update_loan_entry_without_changes(
        self, storage, profile_factory, loan_history_factory
    ) -> None:
        """Обновление кредитной записи без изменяемых полей."""
        old_record = loan_history_factory()

        await storage.save_profiles([(PHONE, profile_factory(), [old_record])])
        await storage.upsert_user_data(
            phone=PHONE,
            profile=None,
            loan_entry=LoanRequestData(loan_id=old_record.loan_id),
        )
        client_profile = await storage.get_profile(PHONE)

        assert len(client_profile.history) == 1
        assert client_profile.history[0] == old_record

    async def test_update_loan_entry_without_profile(
        self, storage, loan_history_factory
    ) -> None:
        """
        Схема корректно обрабатывает невалидные данные
        (обновление/добавление loan_entry без профиля в запросе и БД).
        """
        record = loan_history_factory()
        loan_record = LoanRequestData(**record.model_dump())

        with pytest.raises(HTTPException) as exception:
            await storage.upsert_user_data(
                phone=PHONE,
                profile=None,
                loan_entry=loan_record,
            )

        assert exception.value.status_code == status.HTTP_404_NOT_FOUND

    async def test_update_loan_record_with_invalid_fields(
        self, storage, profile_factory, loan_history_factory
    ) -> None:
        """Схема корректно обрабатывает переданные невалидные данные."""
        old_record = loan_history_factory()

        await storage.save_profiles([(PHONE, profile_factory(), [old_record])])

        with pytest.raises(HTTPException) as exception:
            await storage.upsert_user_data(
                phone=PHONE,
                profile=None,
                loan_entry=LoanRequestData(
                    loan_id=old_record.loan_id, status=OPEN
                ),
            )
        assert (
            exception.value.status_code
            == status.HTTP_422_UNPROCESSABLE_CONTENT
        )

    @pytest.mark.parametrize(
        "rejected_field",
        [
            pytest.param({"amount": 500_000}, id="amount"),
            pytest.param(
                {"product_name": "AnotherProduct"}, id="product_name"
            ),
            pytest.param({"issue_date": "2020-12-20"}, id="issue_date"),
            pytest.param({"term_days": 100}, id="term_days"),
        ],
    )
    async def test_update_loan_entry_with_rejected_fields(
        self,
        storage,
        profile_factory,
        loan_history_factory,
        rejected_field,
    ) -> None:
        """Обновление запрещенных полей кредитной записи."""
        old_record = loan_history_factory()
        payload = {**old_record.model_dump(), **rejected_field}
        loan_entry = LoanRequestData(**payload)

        await storage.save_profiles([(PHONE, profile_factory(), [old_record])])
        with pytest.raises(HTTPException) as exception:
            await storage.upsert_user_data(
                phone=PHONE,
                profile=None,
                loan_entry=loan_entry,
            )
        profile = await storage.get_profile(PHONE)

        assert (
            exception.value.status_code
            == status.HTTP_422_UNPROCESSABLE_CONTENT
        )
        assert profile.history == [old_record]

    async def test_update_loan_entry_with_mixed_fields(
        self, storage, profile_factory, loan_history_factory
    ) -> None:
        """Обновление запрещенных и не запрещенных полей кредитной записи."""
        old_record = loan_history_factory(status=OPEN, close_date=None)
        new_close_date = old_record.issue_date + timedelta(days=90)
        payload = {
            **old_record.model_dump(),
            "status": CLOSED,
            "close_date": new_close_date,
            "amount": 300_000,
        }
        loan_entry = LoanRequestData(**payload)

        await storage.save_profiles([(PHONE, profile_factory(), [old_record])])
        with pytest.raises(HTTPException) as exception:
            await storage.upsert_user_data(
                phone=PHONE,
                profile=None,
                loan_entry=loan_entry,
            )
        old_profile = await storage.get_profile(PHONE)

        assert (
            exception.value.status_code
            == status.HTTP_422_UNPROCESSABLE_CONTENT
        )
        assert old_profile.history[0].status == OPEN
        assert old_profile.history[0].close_date is None

    async def test_all_updates_in_one_lock(
        self, storage, profile_factory, loan_history_factory
    ) -> None:
        """Обновление профиля и истории одной транзакцией."""
        record = loan_history_factory(loan_id=VALID_LOAN_ID)
        loan_record = LoanRequestData(**record.model_dump())

        await storage.save_profiles([(PHONE, profile_factory(), [])])
        created_new_profile = await storage.upsert_user_data(
                phone=PHONE,
                profile=profile_factory(age=40),
                loan_entry=loan_record
        )
        client_profile = await storage.get_profile(PHONE)

        assert created_new_profile is False
        assert client_profile.profile.age == 40
        assert len(client_profile.history) == 1
        assert client_profile.history[0].loan_id == VALID_LOAN_ID


class TestMakeKafkaMessageEvent:
    """Корректная работа метода make_kafka_message_event."""

    async def test_create_new_profile_and_history(
        self, storage, profile_factory, loan_history_factory
    ) -> None:
        """Создание профиля и кредитной истории: флаг - True."""
        profile = profile_factory()
        history_record = loan_history_factory()

        add_record = await storage.make_kafka_message_event(
            phone=PHONE, profile=profile, loan_entry=history_record
        )
        client = await storage.get_profile(PHONE)

        assert add_record is True
        assert client is not None
        assert client.profile == profile
        assert client.history == [history_record]

    async def test_no_client_and_profile(
        self, storage, loan_history_factory
    ) -> None:
        """- если клиента нет и profile is None — KeyError."""
        with pytest.raises(KeyError):
            await storage.make_kafka_message_event(
                phone=PHONE,
                profile=None,
                loan_entry=loan_history_factory(),
            )

    async def test_add_new_loan_history(
        self, storage, profile_factory, loan_history_factory
    ) -> None:
        """Добавление кредитной записи: флаг - True."""
        loan_record = loan_history_factory()
        await storage.save_profiles([(PHONE, profile_factory(), [])])
        client = await storage.get_profile(PHONE)

        add_record = await storage.make_kafka_message_event(
            phone=PHONE, profile=None, loan_entry=loan_record
        )

        assert add_record is True
        assert client is not None
        assert client.history == [loan_record]

    async def test_duplicate_loan_id(
        self, storage, profile_factory, loan_history_factory
    ) -> None:
        """- если loan_id уже есть — ничего не делает, False."""
        record = loan_history_factory()
        await storage.save_profiles([(PHONE, profile_factory(), [record])])
        client = await storage.get_profile(PHONE)

        add_record = await storage.make_kafka_message_event(
            phone=PHONE, profile=None, loan_entry=record
        )

        assert add_record is False
        assert client is not None
        assert client.history == [record]

    async def test_updates_profile(
        self, storage, profile_factory, loan_history_factory
    ) -> None:
        """Обновление профиля существующего клиента."""
        new_profile = profile_factory(age=50)
        await storage.save_profiles([(PHONE, profile_factory(age=25), [])])

        add_record = await storage.make_kafka_message_event(
            phone=PHONE,
            profile=new_profile,
            loan_entry=loan_history_factory(),
        )
        client = await storage.get_profile(PHONE)

        assert add_record is True
        assert client is not None
        assert client.profile.age == 50

    async def test_update_profile_and_add_loan(
        self, storage, profile_factory, loan_history_factory
    ) -> None:
        """Обновление profile и добавление кредитной записи."""
        new_profile = profile_factory(age=50)
        history_record = loan_history_factory()
        await storage.save_profiles([(PHONE, profile_factory(age=25), [])])

        add_record = await storage.make_kafka_message_event(
            phone=PHONE, profile=new_profile, loan_entry=history_record
        )
        client = await storage.get_profile(PHONE)

        assert add_record is True
        assert client is not None
        assert client.profile.age == 50
        assert client.history == [history_record]
