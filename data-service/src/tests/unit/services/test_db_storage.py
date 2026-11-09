from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException, status

from app.constants import CLOSED, OPEN
from app.schemas.loan_history import LoanRequestData
from tests.constants import PHONE, VALID_LOAN_ID


class TestGetProfile:
    """Корректная работа метода get_profile."""

    async def test_returns_mapped_schema(
        self, db_storage, session_mock, profile_model_factory
    ) -> None:
        """Возвращает ProfileStorage из ORM-модели."""
        profile_model = profile_model_factory(phone=PHONE)
        result = MagicMock()
        result.scalar_one_or_none = MagicMock(return_value=profile_model)
        session_mock.execute.return_value = result

        storage = await db_storage.get_profile(PHONE)

        assert storage.profile.age == profile_model.age
        assert (
            storage.profile.employment_type
            == profile_model.employment_type_name
        )
        session_mock.execute.assert_awaited_once()

    async def test_error_404(self, db_storage, session_mock) -> None:
        """Ошибка HTTPException 404."""
        result = MagicMock()
        result.scalar_one_or_none = MagicMock(return_value=None)
        session_mock.execute.return_value = result

        with pytest.raises(HTTPException) as exception:
            await db_storage.get_profile(PHONE)

        assert exception.value.status_code == status.HTTP_404_NOT_FOUND


class TestGetAllProfiles:
    """Корректная работа метода get_all_profiles."""

    async def test_get_profiles(
        self, db_storage, session_mock, profile_model_factory
    ) -> None:
        """Корректное получение результатов."""
        first_phone = "79111111111"
        second_phone = "79222222222"
        first_profile = profile_model_factory(phone=first_phone)
        second_profile = profile_model_factory(phone=second_phone, age=40)
        session_mock.scalars.return_value = [first_profile, second_profile]

        result = await db_storage.get_all_profiles()

        assert set(result) == {first_phone, second_phone}
        assert result[second_phone].profile.age == 40

    async def test_empty_dict(self, db_storage, session_mock) -> None:
        """Пустая БД."""
        session_mock.scalars.return_value = []

        assert await db_storage.get_all_profiles() == {}


class TestUpsertUserData:
    """Корректная работа метода upsert_user_data."""

    async def test_new_client_profile_only(
        self, db_storage, session_mock, profile_factory
    ) -> None:
        """Передан только profile, новый клиент."""
        session_mock.get.return_value = None

        with patch(
            "app.services.db_storage.update_profile",
            new=AsyncMock(return_value=True),
        ) as update_profile_mock:
            created = await db_storage.upsert_user_data(
                phone=PHONE, profile=profile_factory(), loan_entry=None
            )
        call = update_profile_mock.await_args

        update_profile_mock.assert_awaited_once()
        assert call is not None
        args = call.args
        assert created is True
        assert args[0] is session_mock
        assert args[1] == PHONE
        assert args[2] is None

    async def test_existing_client_profile_only(
        self, db_storage, session_mock, profile_factory
    ) -> None:
        """Передан только profile, клиент существует."""
        existing = MagicMock()
        session_mock.get.return_value = existing

        with patch(
            "app.services.db_storage.update_profile",
            new=AsyncMock(return_value=False),
        ) as update_profile_mock:
            created = await db_storage.upsert_user_data(
                phone=PHONE, profile=profile_factory(), loan_entry=None
            )
        call = update_profile_mock.await_args

        assert created is False
        assert call is not None
        assert call.args[2] is existing

    async def test_missing_client_loan_only_error_404(
        self, db_storage, session_mock, loan_history_factory
    ) -> None:
        """Передан только loan, клиента нет, ошибка 404."""
        session_mock.get.return_value = None
        loan = LoanRequestData(**loan_history_factory().model_dump())

        with patch(
            "app.services.db_storage.validate_loan_entry", new=AsyncMock()
        ) as validate_mock, patch(
            "app.services.db_storage.update_loan_entry", new=AsyncMock()
        ) as update_mock:
            with pytest.raises(HTTPException) as exception:
                await db_storage.upsert_user_data(
                    phone=PHONE, profile=None, loan_entry=loan
                )

        assert exception.value.status_code == status.HTTP_404_NOT_FOUND
        validate_mock.assert_not_awaited()
        update_mock.assert_not_awaited()

    async def test_existing_client_loan_only(
        self, db_storage, session_mock, loan_history_factory
    ) -> None:
        """Передан только loan, клиент есть."""
        session_mock.get.return_value = MagicMock()
        loan = LoanRequestData(**loan_history_factory().model_dump())
        existing_loan = MagicMock()

        with patch(
            "app.services.db_storage.validate_loan_entry",
            new=AsyncMock(return_value=existing_loan),
        ) as validate_mock, patch(
            "app.services.db_storage.update_loan_entry", new=AsyncMock()
        ) as update_mock:
            created = await db_storage.upsert_user_data(
                phone=PHONE, profile=None, loan_entry=loan
            )

        assert created is False
        validate_mock.assert_awaited_once_with(session_mock, loan)
        update_mock.assert_awaited_once_with(
            session_mock, PHONE, loan, existing_loan=existing_loan
        )

    async def test_profile_and_loan(
        self, db_storage, session_mock, profile_factory, loan_history_factory
    ) -> None:
        """Передан profile, проверка существования клиента не выполняется."""
        loan = LoanRequestData(**loan_history_factory().model_dump())
        existing_loan = MagicMock()

        with patch(
            "app.services.db_storage.update_profile",
            new=AsyncMock(return_value=True),
        ), patch(
            "app.services.db_storage.validate_loan_entry",
            new=AsyncMock(return_value=existing_loan),
        ) as validate_mock, patch(
            "app.services.db_storage.update_loan_entry", new=AsyncMock()
        ) as update_mock:
            created = await db_storage.upsert_user_data(
                phone=PHONE,
                profile=profile_factory(),
                loan_entry=loan,
            )

        assert created is True
        validate_mock.assert_awaited_once_with(session_mock, loan)
        update_mock.assert_awaited_once_with(
            session_mock, PHONE, loan, existing_loan=existing_loan
        )
