from datetime import date
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException, status

from app.constants import CLOSED, OPEN, PRIME_CREDIT
from app.models import EmploymentType, Loan, LoanStatus
from app.schemas.loan_history import LoanHistory, LoanRequestData
from app.services.profile_services import (
    _add_loan,
    _get_id_by_name,
    _get_product_id,
    _load_loan,
    _merge_loan_fields,
    _validate_update_fields,
    add_loan_from_kafka_message,
    update_loan_entry,
    update_profile,
    validate_loan_entry,
)
from tests.constants import PHONE, VALID_LOAN_ID
from tests.unit.helpers import make_async_session_mock


async def test_get_id_by_name() -> None:
    """Корректная работа ф-ии _get_id_by_name."""
    session = make_async_session_mock()
    result = MagicMock()
    result.scalar_one = MagicMock(return_value=1)
    session.execute.return_value = result

    assert await _get_id_by_name(session, LoanStatus, "open") == 1
    session.execute.assert_awaited_once()


class TestGetProductId:
    """Корректная работа ф-ии _get_product_id."""

    async def test_get_product_id(self) -> None:
        """Возвращает id существующего продукта."""
        session = make_async_session_mock()
        result = MagicMock()
        result.scalar_one_or_none = MagicMock(return_value=1)
        session.execute.return_value = result

        assert await _get_product_id(session, PRIME_CREDIT) == 1

    async def test_unknown_product(self) -> None:
        """Неизвестный продукт."""
        session = make_async_session_mock()
        result = MagicMock()
        result.scalar_one_or_none = MagicMock(return_value=None)
        session.execute.return_value = result

        with pytest.raises(HTTPException) as exception:
            await _get_product_id(session, "Unknown")
        assert (
            exception.value.status_code
            == status.HTTP_422_UNPROCESSABLE_CONTENT
        )


async def test_load_loan() -> None:
    """Корректная работа ф-ии _load_loan."""
    session = make_async_session_mock()
    expected = MagicMock()
    result = MagicMock()
    result.scalar_one_or_none = MagicMock(return_value=expected)
    session.execute.return_value = result

    assert await _load_loan(session, VALID_LOAN_ID) is expected


class TestAddLoan:
    """Корректная работа ф-ии _add_loan."""

    async def test_builds_loan(self, loan_history_factory) -> None:
        """Формирует ORM-модель Loan с корректными полями."""
        session = make_async_session_mock()
        record = loan_history_factory()

        with patch(
            "app.services.profile_services._get_product_id",
            new=AsyncMock(return_value=1),
        ) as get_product_mock, patch(
            "app.services.profile_services._get_id_by_name",
            new=AsyncMock(return_value=1),
        ):
            await _add_loan(session, PHONE, record)
        session.add.assert_called_once()
        loan_model = session.add.call_args.args[0]

        get_product_mock.assert_awaited_once_with(session, record.product_name)
        assert isinstance(loan_model, Loan)
        assert loan_model.loan_id == record.loan_id
        assert loan_model.product_id == 1
        assert loan_model.amount == record.amount
        assert loan_model.term_days == record.term_days
        assert loan_model.status_id == 1
        assert loan_model.phone == PHONE
        assert loan_model.close_date is not None

    async def test_open_loan_has_no_close_date(
        self, loan_history_factory
    ) -> None:
        """При status=open close_date=None."""
        session = make_async_session_mock()
        record = loan_history_factory(status=OPEN, close_date=None)

        with patch(
            "app.services.profile_services._get_product_id",
            new=AsyncMock(return_value=3),
        ), patch(
            "app.services.profile_services._get_id_by_name",
            new=AsyncMock(return_value=1),
        ):
            await _add_loan(session, PHONE, record)

        assert session.add.call_args.args[0].close_date is None


class TestAddLoanFromKafkaMessage:
    """Корректная работа ф-ии add_loan_from_kafka_message."""

    async def test_add_new_loan(self, loan_history_factory) -> None:
        """- иначе добавляет запись, True."""
        session = make_async_session_mock()
        loan = loan_history_factory()

        with patch(
            "app.services.profile_services._load_loan",
            new=AsyncMock(return_value=None),
        ), patch(
            "app.services.profile_services._get_product_id",
            new=AsyncMock(return_value=1),
        ), patch(
            "app.services.profile_services._get_id_by_name",
            new=AsyncMock(return_value=1),
        ):
            added = await add_loan_from_kafka_message(session, PHONE, loan)

        assert added is True
        session.add.assert_called_once()

    async def test_existing_loan(self, loan_history_factory) -> None:
        """- если loan_id уже есть — ничего не делает, False;"""
        session = make_async_session_mock()
        loan = loan_history_factory()

        with patch(
            "app.services.profile_services._load_loan",
            new=AsyncMock(return_value=MagicMock()),
        ):
            added = await add_loan_from_kafka_message(session, PHONE, loan)

        assert added is False
        session.add.assert_not_called()


class TestUpdateProfile:
    """Корректная работа ф-ии update_profile."""

    async def test_creates_new_profile(self, profile_factory) -> None:
        """Новый клиент создаётся и добавляется в сессию."""
        session = make_async_session_mock()
        profile = profile_factory()

        with patch(
            "app.services.profile_services._get_id_by_name",
            new=AsyncMock(return_value=2),
        ) as get_id_mock:
            created = await update_profile(session, PHONE, None, profile)
        model = session.add.call_args.args[0]

        session.add.assert_called_once()
        assert created is True
        assert model.phone == PHONE
        assert model.age == profile.age
        assert model.monthly_income == profile.monthly_income
        assert model.employment_type_id == 2
        assert model.has_property == profile.has_property
        get_id_mock.assert_awaited_once_with(
            session, EmploymentType, profile.employment_type
        )

    async def test_updates_existing_profile(self, profile_factory) -> None:
        """Существующий клиент, поля перезаписываются."""
        session = make_async_session_mock()
        existing = MagicMock()
        profile = profile_factory(age=60, monthly_income=10000)

        with patch(
            "app.services.profile_services._get_id_by_name",
            new=AsyncMock(return_value=2),
        ):
            created = await update_profile(session, PHONE, existing, profile)

        assert created is False
        assert existing.age == 60
        assert existing.monthly_income == 10000
        assert existing.employment_type_id == 2
        assert existing.has_property == profile.has_property
        session.add.assert_not_called()


class TestUpdateLoanEntry:
    """Корректная работа ф-ии update_loan_entry."""

    async def test_new_loan(self, loan_history_factory) -> None:
        """Новый loan_id."""
        session = make_async_session_mock()
        loan = LoanRequestData(**loan_history_factory().model_dump())

        with patch(
            "app.services.profile_services._add_loan", new=AsyncMock()
        ) as add_mock:
            await update_loan_entry(session, PHONE, loan, existing_loan=None)

        assert add_mock.await_args is not None
        add_mock.assert_awaited_once()
        args = add_mock.await_args.args
        assert args[0] is session
        assert args[1] == PHONE
        assert isinstance(args[2], LoanHistory)

    async def test_no_new_fields(self, loan_history_model_factory) -> None:
        """Пустой апдейт(нет новых полей), нет обращения к БД."""
        session = make_async_session_mock()
        existing = loan_history_model_factory()
        loan = LoanRequestData(loan_id=VALID_LOAN_ID)

        with patch(
            "app.services.profile_services._get_id_by_name", new=AsyncMock()
        ) as get_id_mock:
            await update_loan_entry(
                session, PHONE, loan, existing_loan=existing
            )

        get_id_mock.assert_not_called()

    async def test_update_status_to_open(
        self, loan_history_model_factory
    ) -> None:
        """Обновляется status=open, close_date очищается."""
        session = make_async_session_mock()
        existing = loan_history_model_factory(status_name=CLOSED)
        loan = LoanRequestData(
            loan_id=VALID_LOAN_ID, status=OPEN, close_date=None
        )

        with patch(
            "app.services.profile_services._get_id_by_name",
            new=AsyncMock(return_value=1),
        ) as get_id_mock:
            await update_loan_entry(
                session, PHONE, loan, existing_loan=existing
            )

        assert existing.status_id == 1
        assert existing.close_date is None
        get_id_mock.assert_awaited_once_with(session, LoanStatus, OPEN)

    async def test_update_close_date(self, loan_history_model_factory) -> None:
        """Апдейт close_date."""
        session = make_async_session_mock()
        existing = loan_history_model_factory(status_name=CLOSED)
        loan = LoanRequestData(
            loan_id=VALID_LOAN_ID, close_date=date(2025, 12, 1)
        )

        with patch(
            "app.services.profile_services._get_id_by_name",
            new=AsyncMock(return_value=2),
        ) as get_id_mock:
            await update_loan_entry(
                session, PHONE, loan, existing_loan=existing
            )

        assert existing.close_date is not None
        assert existing.close_date.date().isoformat() == "2025-12-01"
        get_id_mock.assert_awaited_once_with(session, LoanStatus, CLOSED)


class TestValidateLoanEntry:
    """Корректная работа ф-ии validate_loan_entry."""

    async def test_new_loan_id_valid(self, loan_history_factory) -> None:
        """Валидный новый loan_id."""
        session = make_async_session_mock()
        loan = LoanRequestData(**loan_history_factory().model_dump())

        with patch(
            "app.services.profile_services._load_loan",
            new=AsyncMock(return_value=None),
        ):
            result = await validate_loan_entry(session, loan)

        assert result is None

    async def test_update_forbidden_field(
        self, loan_history_factory, loan_history_model_factory
    ) -> None:
        """Апдейт запрещённого поля."""
        session = make_async_session_mock()
        existing = loan_history_model_factory()
        loan = LoanRequestData(
            **loan_history_factory(amount=150_000).model_dump()
        )

        with patch(
            "app.services.profile_services._load_loan",
            new=AsyncMock(return_value=existing),
        ):
            with pytest.raises(HTTPException) as exception:
                await validate_loan_entry(session, loan)
        assert (
            exception.value.status_code
            == status.HTTP_422_UNPROCESSABLE_CONTENT
        )

    async def test_update_without_new_fields(
        self, loan_history_model_factory
    ) -> None:
        """Апдейт без полей."""
        session = make_async_session_mock()
        existing = loan_history_model_factory()
        loan = LoanRequestData(loan_id=VALID_LOAN_ID)

        with patch(
            "app.services.profile_services._load_loan",
            new=AsyncMock(return_value=existing),
        ):
            result = await validate_loan_entry(session, loan)

        assert result is existing

    async def test_update_status_and_close_date(
        self, loan_history_model_factory
    ) -> None:
        """Корректный апдейт status и close_date."""
        session = make_async_session_mock()
        existing = loan_history_model_factory(status_name=CLOSED)
        loan = LoanRequestData(
            loan_id=VALID_LOAN_ID, status=OPEN, close_date=None
        )

        with patch(
            "app.services.profile_services._load_loan",
            new=AsyncMock(return_value=existing),
        ):
            result = await validate_loan_entry(session, loan)

        assert result is existing


class TestValidateUpdateFields:
    """Корректная работа ф-ии _validate_update_fields."""

    @pytest.mark.parametrize(
        "field",
        [
            {"status": CLOSED},
            {"close_date": "2025-10-01"},
            {"status": CLOSED, "close_date": "2025-10-01"},
            {},
        ],
    )
    def test_validate_update_fields(self, field) -> None:
        """Корректная работа метода _validate_update_fields."""
        _validate_update_fields(field)

    @pytest.mark.parametrize(
        "field",
        [
            {"amount": 500_000},
            {"product_name": PRIME_CREDIT},
            {"issue_date": "2020-01-01"},
            {"term_days": 100},
            {"status": CLOSED, "amount": 500_000},
        ],
    )
    def test_validate_update_invalid_fields(
        self, field: dict[str, Any]
    ) -> None:
        """Запрещённые поля вызывают HTTPException 422."""
        with pytest.raises(HTTPException) as exception:
            _validate_update_fields(field)
        assert (
            exception.value.status_code
            == status.HTTP_422_UNPROCESSABLE_CONTENT
        )
        assert (
            "Разрешено изменять только поля status и close_date"
            in exception.value.detail
        )


class TestMergeLoanFields:
    """Корректная работа ф-ии _merge_loan_fields."""

    def test_merges_current_and_new_fields(
        self, loan_history_model_factory
    ) -> None:
        """Собирает LoanHistory из текущей записи и новых полей."""
        existing = loan_history_model_factory(
            status_name=OPEN, close_date=None
        )

        result = _merge_loan_fields(
            existing, {"status": CLOSED, "close_date": date(2025, 10, 1)}
        )

        assert isinstance(result, LoanHistory)
        assert result.loan_id == existing.loan_id
        assert result.amount == existing.amount
        assert result.product_name == existing.product_name
        assert result.status == CLOSED
        assert result.close_date == date(2025, 10, 1)

    def test_take_fields_from_record_for_new_fields_data(
        self, loan_history_model_factory
    ) -> None:
        """Поля, отсутствующие в new_fields_data, берутся из записи."""
        existing = loan_history_model_factory()

        result = _merge_loan_fields(existing, {"close_date": date(2025, 12, 1)})

        assert result.status == CLOSED
        assert result.close_date == date(2025, 12, 1)
        assert result.amount == existing.amount
        assert result.product_name == existing.product_name
        assert result.issue_date == existing.issue_date.date()

    def test_invalid_merged_record(
        self, loan_history_model_factory
    ) -> None:
        """Невалидный результат."""
        existing = loan_history_model_factory()

        with pytest.raises(HTTPException) as exception:
            _merge_loan_fields(existing, {"status": "invalid_status"})

        assert (
            exception.value.status_code
            == status.HTTP_422_UNPROCESSABLE_CONTENT
        )
