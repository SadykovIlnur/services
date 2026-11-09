from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.db import seed_data as seed_module
from app.db.seed_data import (
    _empty_db_check,
    _parse_bool,
    _parse_datetime,
    _parse_required_datetime,
    _read_csv,
    _seed_base,
    _seed_loans,
    _seed_profiles,
    seed_data,
)
from app.models import (
    EmploymentType,
    Loan,
    LoanStatus,
    Product,
    Profile,
)
from tests.unit.db.helpers import (
    make_seed_steps,
    make_session_factory,
    patch_session_factory,
)


class TestReadCsv:
    """Корректная работа ф-ии _read_csv."""

    def test_returns_list_of_dicts(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path
    ) -> None:
        """CSV читается в список словарей."""
        csv_path = tmp_path / "sample.csv"
        csv_path.write_text(
            "id,name\n1,value1\n2,value2\n", encoding="utf-8"
        )
        monkeypatch.setattr(seed_module, "DATA_DIR", tmp_path)

        result = _read_csv("sample.csv")

        assert result == [
            {"id": "1", "name": "value1"},
            {"id": "2", "name": "value2"},
        ]

    def test_missing_file(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path
    ) -> None:
        """Отсутствует файл."""
        monkeypatch.setattr(seed_module, "DATA_DIR", tmp_path)

        with pytest.raises(FileNotFoundError):
            _read_csv("sample.csv")


class TestParseBool:
    """Корректная работа ф-ии _parse_bool."""

    @pytest.mark.parametrize(
        "value",
        [
            pytest.param("true", id="lower_true"),
            pytest.param("True", id="title_true"),
            pytest.param("TRUE", id="upper_true"),
            pytest.param("1", id="digit_1"),
            pytest.param("yes", id="yes"),
            pytest.param("Y", id="upper_y"),
            pytest.param("  y  ", id="y_with_spaces"),
        ],
    )
    def test_truthy_values(self, value: str) -> None:
        """True-значения."""
        assert _parse_bool(value) is True

    @pytest.mark.parametrize(
        "value",
        [
            pytest.param("false", id="lower_false"),
            pytest.param("False", id="title_false"),
            pytest.param("FALSE", id="upper_false"),
            pytest.param("0", id="digit_0"),
            pytest.param("no", id="no"),
            pytest.param("N", id="upper_n"),
            pytest.param("  n  ", id="n_with_spaces"),
        ],
    )
    def test_falsy_values(self, value: str) -> None:
        """False-значения."""
        assert _parse_bool(value) is False

    @pytest.mark.parametrize(
        "value",
        [
            pytest.param("maybe", id="unknown_word"),
            pytest.param("", id="empty"),
            pytest.param("2", id="digit_2"),
            pytest.param("tru e", id="broken_word"),
        ],
    )
    def test_invalid_values(self, value: str) -> None:
        """Невалидные значения."""
        with pytest.raises(ValueError):
            _parse_bool(value)


class TestParseDatetime:
    """Корректная работа ф-ии _parse_bool."""

    @pytest.mark.parametrize(
        "value",
        [
            pytest.param("", id="empty"),
            pytest.param("  ", id="whitespace"),
        ],
    )
    def test_none_datetime(self, value: str) -> None:
        """- пусто    в None"""
        assert _parse_datetime(value) is None

    def test_today(self) -> None:
        """- today    в сегодня (UTC)"""
        before_parse = datetime.now(tz=UTC)
        result = _parse_datetime("today")
        after_parse = datetime.now(tz=UTC)

        assert result is not None
        assert before_parse <= result <= after_parse

    @pytest.mark.parametrize(
        "days",
        [
            pytest.param(0, id="today"),
            pytest.param(1, id="minus_1"),
            pytest.param(5, id="minus_5"),
            pytest.param(30, id="minus_30"),
        ],
    )
    def test_today_minus_nd(self, days: int) -> None:
        """- today-Nd в сегодня минус N дней"""
        before_parse = datetime.now(tz=UTC) - timedelta(days=days)
        result = _parse_datetime(f"today-{days}d")
        after_parse = datetime.now(tz=UTC) - timedelta(days=days)

        assert result is not None
        assert before_parse <= result <= after_parse

    @pytest.mark.parametrize(
        "days",
        [
            pytest.param(0, id="today"),
            pytest.param(1, id="plus_1"),
            pytest.param(5, id="plus_5"),
            pytest.param(30, id="plus_30"),
        ],
    )
    def test_today_plus_nd(self, days: int) -> None:
        """- today+Nd в сегодня плюс N дней"""
        before_parse = datetime.now(tz=UTC) + timedelta(days=days)
        result = _parse_datetime(f"today+{days}d")
        after_parse = datetime.now(tz=UTC) + timedelta(days=days)

        assert result is not None
        assert before_parse <= result <= after_parse

    def test_iso_date_only(self) -> None:
        """ISO-дата без времени."""
        assert (
            _parse_datetime("2025-01-15") == datetime(2025, 1, 15, tzinfo=UTC)
        )

    def test_iso_datetime_naive(self) -> None:
        """Naive ISO-datetime получает tz=UTC."""
        assert (
            _parse_datetime("2025-01-15T10:30:00")
            == datetime(2025, 1, 15, 10, 30, 0, tzinfo=UTC)
        )

    def test_iso_datetime_aware(self) -> None:
        """Aware ISO-datetime не перезаписывается."""
        assert (
            _parse_datetime("2025-01-15T10:30:00+00:00")
            == datetime(2025, 1, 15, 10, 30, 0, tzinfo=UTC)
        )

    def test_iso_datetime_with_offset(self) -> None:
        """ISO с ненулевым offset."""
        date_time = _parse_datetime("2025-01-15T10:30:00+03:00")

        assert date_time is not None
        assert date_time.utcoffset() == timedelta(hours=3)

    def test_invalid_datetime(self) -> None:
        """Невалидная строка."""
        with pytest.raises(ValueError):
            _parse_datetime("date_time")


class TestParseRequiredDatetime:
    """Корректная работа ф-ии _parse_required_datetime."""

    def test_valid_date(self) -> None:
        """Корректная дата."""
        assert (
            _parse_required_datetime("2025-01-15")
            == datetime(2025, 1, 15, tzinfo=UTC)
        )

    @pytest.mark.parametrize(
        "value",
        [
            pytest.param("", id="empty"),
            pytest.param("   ", id="whitespace"),
        ],
    )
    def test_empty_value(self, value: str) -> None:
        """Пустая строка."""
        with pytest.raises(ValueError):
            _parse_required_datetime(value)


class TestEmptyDbCheck:
    """Корректная работа ф-ии _empty_db_check."""

    async def test_all_tables_empty(self) -> None:
        """Все таблицы пустые."""
        session = MagicMock()
        session.scalar = AsyncMock(return_value=None)

        result = await _empty_db_check(session)

        assert result is True
        assert session.scalar.await_count == len(seed_module._SEEDED_MODELS)

    async def test_table_not_empty(self) -> None:
        """Имеется непустая таблица."""
        session = MagicMock()
        session.scalar = AsyncMock(side_effect=[1, None, None, None, None])

        result = await _empty_db_check(session)

        assert result is False
        assert session.scalar.await_count == 1


@pytest.mark.parametrize(
    "filename,model",
    [
        pytest.param(
            "employment_type.csv", EmploymentType, id="employment_type"
        ),
        pytest.param("loan_status.csv", LoanStatus, id="loan_status"),
        pytest.param("product.csv", Product, id="product"),
    ],
)
async def test_seed_base(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
    filename: str,
    model: type,
) -> None:
    """Корректная работа ф-ии _seed_base."""
    csv_path = tmp_path / filename
    csv_path.write_text("id,name\n1,value1\n2,value2\n", encoding="utf-8")
    monkeypatch.setattr(seed_module, "DATA_DIR", tmp_path)
    session = MagicMock()
    session.merge = AsyncMock()

    await _seed_base(session, filename, model)
    objects = [call.args[0] for call in session.merge.await_args_list]

    assert session.merge.await_count == 2
    assert all(isinstance(object, model) for object in objects)
    assert (objects[0].id, objects[0].name) == (1, "value1")
    assert (objects[1].id, objects[1].name) == (2, "value2")


class TestSeedProfiles:
    """Корректная работа ф-ии _seed_profiles."""

    async def test_parses_all_fields(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path
    ) -> None:
        """Все поля корректно парсятся из CSV."""
        csv_path = tmp_path / "profile.csv"
        csv_path.write_text(
            "phone,age,monthly_income,employment_type_id,has_property\n"
            "79111111111,30,80000,1,true\n"
            "79111111112,45,120000,2,false\n",
            encoding="utf-8",
        )
        monkeypatch.setattr(seed_module, "DATA_DIR", tmp_path)
        session = MagicMock()
        session.merge = AsyncMock()

        await _seed_profiles(session)
        profiles = [call.args[0] for call in session.merge.await_args_list]
        first_profile, second_profile = profiles

        assert session.merge.await_count == 2
        assert all(isinstance(profile, Profile) for profile in profiles)
        assert first_profile.phone == "79111111111"
        assert first_profile.age == 30
        assert first_profile.monthly_income == 80_000
        assert first_profile.employment_type_id == 1
        assert first_profile.has_property is True
        assert second_profile.phone == "79111111112"
        assert second_profile.age == 45
        assert second_profile.monthly_income == 120_000
        assert second_profile.employment_type_id == 2
        assert second_profile.has_property is False

    async def test_invalid_bool(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path
    ) -> None:
        """Невалидный bool в CSV."""
        csv_path = tmp_path / "profile.csv"
        csv_path.write_text(
            "phone,age,monthly_income,employment_type_id,has_property\n"
            "79111111111,30,80000,1,bool\n",
            encoding="utf-8",
        )
        monkeypatch.setattr(seed_module, "DATA_DIR", tmp_path)
        session = MagicMock()
        session.merge = AsyncMock()

        with pytest.raises(ValueError):
            await _seed_profiles(session)


class TestSeedLoans:
    """Корректная работа ф-ии _seed_profiles."""

    async def test_parses_all_fields_and_optional_close_date(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path
    ) -> None:
        """Все поля корректно парсятся из CSV. Пустой close_date → None."""
        csv_path = tmp_path / "loan.csv"
        csv_path.write_text(
            "loan_id,product_id,amount,issue_date,term_days,"
            "status_id,close_date,phone\n"
            "loan_79111111111_20230115120000,6,150000,"
            "2025-01-01,90,1,today,79111111111\n"
            "loan_79111111111_20240115120000,6,200000,"
            "2024-02-01,60,2,,79111111111\n",
            encoding="utf-8",
        )
        monkeypatch.setattr(seed_module, "DATA_DIR", tmp_path)
        session = MagicMock()
        session.merge = AsyncMock()

        await _seed_loans(session)
        loans = [call.args[0] for call in session.merge.await_args_list]
        first_loan, secondloan = loans

        assert session.merge.await_count == 2
        assert all(isinstance(loan, Loan) for loan in loans)
        assert first_loan.loan_id == "loan_79111111111_20230115120000"
        assert first_loan.product_id == 6
        assert first_loan.amount == 150_000
        assert first_loan.issue_date == datetime(2025, 1, 1, tzinfo=UTC)
        assert first_loan.term_days == 90
        assert first_loan.status_id == 1
        assert first_loan.close_date is not None
        assert first_loan.phone == "79111111111"
        assert secondloan.close_date is None

    async def test_empty_issue_date(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path
    ) -> None:
        """Пустой issue_date."""
        csv_path = tmp_path / "loan.csv"
        csv_path.write_text(
            "loan_id,product_id,amount,issue_date,term_days,"
            "status_id,close_date,phone\n"
            "loan_79111111111_20230115120000,6,150000,,90,1,,79111111111\n",
            encoding="utf-8",
        )
        monkeypatch.setattr(seed_module, "DATA_DIR", tmp_path)
        session = MagicMock()
        session.merge = AsyncMock()

        with pytest.raises(ValueError):
            await _seed_loans(session)


class TestSeedData:
    """Корректная работа ф-ии seed_data."""

    async def test_correct_work_with_right_order(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Корректная работа c правильным порядком."""
        calls: list[str] = []
        for name, fake in make_seed_steps(calls).items():
            monkeypatch.setattr(seed_module, name, fake)

        commit_mock, mock_factory = make_session_factory()
        patch_session_factory(monkeypatch, mock_factory)

        await seed_data()

        assert calls == [
            "empty_check",
            "base:employment_type.csv",
            "base:loan_status.csv",
            "base:product.csv",
            "profiles",
            "loans",
        ]
        commit_mock.assert_awaited_once()

    async def test_empty_db_check_skip_all(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Если БД не пустая, ничего не делаем."""
        calls: list[str] = []
        for name, fake in make_seed_steps(calls, empty_db=False).items():
            monkeypatch.setattr(seed_module, name, fake)
        commit_mock, mock_factory = make_session_factory()
        patch_session_factory(monkeypatch, mock_factory)

        await seed_data()

        commit_mock.assert_not_awaited()
        assert calls == ["empty_check"]
