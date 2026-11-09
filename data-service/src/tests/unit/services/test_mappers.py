from datetime import UTC, date, datetime
from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from app.constants import (
    CLOSED,
    FREELANCE,
    FULL_TIME,
    OPEN,
    PRIME_CREDIT,
)
from app.schemas.loan_history import LoanHistory
from app.schemas.profile import Profile
from app.services.mappers import (
    ProfileStorage,
    date_to_datetime,
    loan_history_model_to_schema,
    make_profile_schema,
    profile_model_to_schema,
    product_model_to_schema,
)
from tests.constants import VALID_LOAN_ID


class TestDateToDatetime:
    """Корректная работа ф-ии date_to_datetime."""

    @pytest.mark.parametrize(
        "value",
        [
            pytest.param(date(2025, 1, 15), id="regular"),
            pytest.param(date(2024, 2, 29), id="leap_day"),
            pytest.param(date(2025, 12, 31), id="end_of_year"),
            pytest.param(date(2020, 1, 1), id="epoch"),
            pytest.param(date(1999, 12, 31), id="pre_2000"),
        ],
    )
    def test_returns_utc_midnight(self, value: date) -> None:
        date_time = date_to_datetime(value)

        assert isinstance(date_time, datetime)
        assert date_time.year == value.year
        assert date_time.month == value.month
        assert date_time.day == value.day
        assert (date_time.hour, date_time.minute, date_time.second) == (0, 0, 0)
        assert date_time.microsecond == 0
        assert date_time.tzinfo is UTC

    def test_calendar_day_is_preserved(self) -> None:
        """Часовой пояс не сдвигает дату."""
        date_time = date(2025, 6, 15)

        assert date_to_datetime(date_time).date() == date_time

    def test_datetime_input_keeps_only_date_part(self) -> None:
        """datetime обрабатывается по date-части."""
        value = datetime(2025, 6, 15, 23, 59, 59, tzinfo=UTC)

        date_time = date_to_datetime(value)

        assert date_time == datetime(2025, 6, 15, tzinfo=UTC)


class TestProfileModelToSchema:
    """Корректная работа ф-ии profile_model_to_schema."""

    def test_maps_all_fields(self, profile_model_factory) -> None:
        model = profile_model_factory(
            age=28,
            monthly_income=45_000,
            employment_type_name=FULL_TIME,
            has_property=True,
        )

        schema = profile_model_to_schema(model)

        assert isinstance(schema, Profile)
        assert schema.age == 28
        assert schema.monthly_income == 45_000
        assert schema.employment_type == FULL_TIME
        assert schema.has_property is True

    @pytest.mark.parametrize(
        "employment_type", [FULL_TIME, FREELANCE]
    )
    def test_employment_type_name(
        self, profile_model_factory, employment_type: str
    ) -> None:
        """В схеме employment_type берётся из employment_type_name."""
        model = profile_model_factory(employment_type_name=employment_type)

        schema = profile_model_to_schema(model)

        assert schema.employment_type == employment_type

    def test_reads_employment_type_name(self) -> None:
        """Проверка, что читается именно employment_type_name."""
        model = MagicMock()
        model.age = 28
        model.monthly_income = 45_000
        model.employment_type_name = FULL_TIME
        model.has_property = True

        schema = profile_model_to_schema(model)

        assert schema.employment_type == FULL_TIME

    @pytest.mark.parametrize(
        "age,monthly_income,has_property",
        [
            pytest.param(0, 0, False, id="zero_min"),
            pytest.param(120, 45_000, True, id="max_age"),
        ],
    )
    def test_boundary_values(
        self,
        profile_model_factory,
        age: int,
        monthly_income: int,
        has_property: bool,
    ) -> None:
        """Граничные значения полей."""
        model = profile_model_factory(
            age=age,
            monthly_income=monthly_income,
            has_property=has_property,
        )

        schema = profile_model_to_schema(model)

        assert schema.age == age
        assert schema.monthly_income == monthly_income
        assert schema.has_property is has_property


class TestLoanHistoryModelToSchema:
    """Корректная работа ф-ии loan_history_model_to_schema."""

    def test_maps_all_fields_with_close_date(
        self, loan_history_model_factory
    ) -> None:
        model = loan_history_model_factory(
            loan_id=VALID_LOAN_ID,
            product_name=PRIME_CREDIT,
            amount=150_000,
            issue_date=datetime(2025, 1, 1, tzinfo=UTC),
            term_days=90,
            status=CLOSED,
            close_date=datetime(2025, 10, 1, tzinfo=UTC),
        )

        schema = loan_history_model_to_schema(model)

        assert isinstance(schema, LoanHistory)
        assert schema.loan_id == VALID_LOAN_ID
        assert schema.product_name == PRIME_CREDIT
        assert schema.amount == 150_000
        assert schema.issue_date == date(2025, 1, 1)
        assert schema.term_days == 90
        assert schema.status == CLOSED
        assert schema.close_date == date(2025, 10, 1)

    def test_datetime_is_converted_to_date(
        self, loan_history_model_factory
    ) -> None:
        """issue_date и close_date обрезаются до date."""
        model = loan_history_model_factory(
            issue_date=datetime(2025, 1, 1, 12, 30, 45, tzinfo=UTC),
            close_date=datetime(2025, 10, 1, 18, 0, 0, tzinfo=UTC),
        )

        schema = loan_history_model_to_schema(model)

        assert schema.issue_date == date(2025, 1, 1)
        assert schema.close_date == date(2025, 10, 1)

    def test_close_date_for_open_loan(
        self, loan_history_model_factory
    ) -> None:
        """Для открытого займа close_date = None."""
        model = loan_history_model_factory(
            status_name=OPEN, close_date=None
        )

        schema = loan_history_model_to_schema(model)

        assert schema.status == OPEN
        assert schema.close_date is None

    @pytest.mark.parametrize(
        "status", [OPEN, CLOSED]
    )
    def test_status_name(
        self, loan_history_model_factory, status: str
    ) -> None:
        """Status берётся из status_name."""
        if status == OPEN:
            model = loan_history_model_factory(
                status_name=status, close_date=None
            )
        else:
            model = loan_history_model_factory(status_name=status)

        schema = loan_history_model_to_schema(model)

        assert schema.status == status

    def test_product_name(self, loan_history_model_factory) -> None:
        """Product_name берется из loan.product_name."""
        model = loan_history_model_factory(product_name="ProductName")

        schema = loan_history_model_to_schema(model)

        assert schema.product_name == "ProductName"

    @pytest.mark.parametrize(
        "amount,term_days",
        [
            pytest.param(0, 0, id="zero_values"),
        ],
    )
    def test_amount_and_term_days_boundary_values(
        self, loan_history_model_factory, amount: int, term_days: int
    ) -> None:
        model = loan_history_model_factory(
            amount=amount, term_days=term_days
        )

        schema = loan_history_model_to_schema(model)

        assert schema.amount == amount
        assert schema.term_days == term_days


class TestMakeProfileSchema:
    """Корректная работа ф-ии make_profile_schema."""

    def test_make_profile_schema(
        self, profile_model_factory, loan_history_model_factory
    ) -> None:
        """Корректная работа ф-ии make_profile_schema."""
        profile_model = profile_model_factory(
            loans=[loan_history_model_factory()]
        )

        profile_storage = make_profile_schema(profile_model)

        assert profile_storage.profile.age == 28
        assert len(profile_storage.history) == 1
        assert profile_storage.history[0].loan_id == VALID_LOAN_ID

    def test_empty_history(self, profile_model_factory) -> None:
        """Пустая история, пустой список в ProfileStorage."""
        profile_model = profile_model_factory(loans=[])

        result = make_profile_schema(profile_model)

        assert isinstance(result, ProfileStorage)
        assert isinstance(result.profile, Profile)
        assert result.history == []

    def test_order_of_loans(
        self, profile_model_factory, loan_history_model_factory
    ) -> None:
        """Порядок займов в history совпадает с порядком в profile.loans."""
        loan_ids = [
            "loan_79111111111_20240101120000",
            "loan_79111111111_20240201120000",
            "loan_79111111111_20240301120000",
        ]
        loans = [
            loan_history_model_factory(loan_id=loan_id)
            for loan_id in loan_ids
        ]
        profile_model = profile_model_factory(loans=loans)

        result = make_profile_schema(profile_model)

        assert [history.loan_id for history in result.history] == loan_ids

    def test_result_history_is_new_list(
        self, profile_model_factory, loan_history_model_factory
    ) -> None:
        """History — новый список, а не тот же объект, что profile.loans."""
        loans = [loan_history_model_factory()]
        profile_model = profile_model_factory(loans=loans)

        profile_storage = make_profile_schema(profile_model)

        assert profile_storage.history is not loans


class TestProfileStorage:
    """Корректная работа class ProfileStorage."""

    def test_stores_profile_and_history(
        self, profile_factory, loan_history_factory
    ) -> None:
        """Сохраняет ссылки на profile и history без копирования."""
        profile = profile_factory()
        history = [loan_history_factory()]

        storage = ProfileStorage(profile=profile, history=history)

        assert storage.profile is profile
        assert storage.history is history

    def test_equality_with_same_values(
        self, profile_factory, loan_history_factory
    ) -> None:
        """Два экземпляра с одинаковыми значениями."""
        profile = profile_factory()
        history = [loan_history_factory()]

        first_profile_storage = ProfileStorage(
            profile=profile, history=history
        )
        second_profile_storage = ProfileStorage(
            profile=profile, history=history
        )

        assert first_profile_storage == second_profile_storage

    def test_different_values(self, profile_factory) -> None:
        """Два экземпляра с разными значениями."""
        first_profile_storage = ProfileStorage(
            profile=profile_factory(age=20), history=[]
        )
        second_profile_storage = ProfileStorage(
            profile=profile_factory(age=30), history=[]
        )

        assert first_profile_storage != second_profile_storage

    def test_different_history(
        self, profile_factory, loan_history_factory
    ) -> None:
        """Два экземпляра с разными значениями history."""
        profile = profile_factory()
        first_profile_storage = ProfileStorage(
            profile=profile,
            history=[
                loan_history_factory(
                    loan_id="loan_79111111111_20240101120000"
                )
            ],
        )
        second_profile_storage = ProfileStorage(
            profile=profile,
            history=[
                loan_history_factory(
                    loan_id="loan_79111111111_20240201120000"
                )
            ],
        )

        assert first_profile_storage != second_profile_storage


def test_product_model_to_schema(credit_product_factory) -> None:
    """Корректная работа ф-ии product_model_to_schema."""
    schema = product_model_to_schema(credit_product_factory())

    assert schema.name == PRIME_CREDIT
    assert schema.max_amount == 30_000
    assert schema.term_days == 30
    assert schema.interest_rate_daily == Decimal("2.0")
