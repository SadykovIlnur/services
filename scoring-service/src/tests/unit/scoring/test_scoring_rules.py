from datetime import UTC, datetime, timedelta

import pytest

from app.constants import FREELANCE, FULL_TIME, UNEMPLOYED, EmploymentType
from app.scoring.scoring_rules import (
    calculate_age_score,
    calculate_credit_history_age_score,
    calculate_employment_type_score,
    calculate_has_property_score,
    calculate_last_credit_amount_score,
    calculate_monthly_income_score,
    calculate_pioneer_score,
    calculate_repeater_score,
)


@pytest.mark.parametrize(
    ("age", "score"),
    [
        pytest.param(0, 0, id="zero_age"),
        pytest.param(1, 0, id="below_min_age"),
        pytest.param(17, 0, id="one_year_below_min"),
        pytest.param(18, 1, id="age_lower_boundary"),
        pytest.param(19, 1, id="lower_range_inside"),
        pytest.param(25, 1, id="lower_range_upper_boundary"),
        pytest.param(26, 3, id="middle_range_lower_boundary"),
        pytest.param(39, 3, id="middle_range_inside"),
        pytest.param(40, 3, id="middle_range_upper_boundary"),
        pytest.param(41, 2, id="older_range_lower_boundary"),
        pytest.param(119, 2, id="older_range_inside"),
        pytest.param(120, 2, id="older_range_upper_boundary"),
    ],
)
def test_calculate_age_score(age: int, score: int) -> None:
    """Корректное начисление баллов за возраст."""
    assert calculate_age_score(age) == score


@pytest.mark.parametrize(
    ("monthly_income", "score"),
    [
        pytest.param(0, 0, id="zero_income"),
        pytest.param(9_999, 0, id="one_below_min"),
        pytest.param(10_000, 1, id="low_range_lower_boundary"),
        pytest.param(15_000, 1, id="low_range_inside"),
        pytest.param(29_999, 1, id="low_range_upper_boundary"),
        pytest.param(30_000, 2, id="middle_range_lower_boundary"),
        pytest.param(35_000, 2, id="middle_range_inside"),
        pytest.param(49_999, 2, id="middle_range_upper_boundary"),
        pytest.param(50_000, 3, id="high_range_lower_boundary"),
        pytest.param(1_000_000, 3, id="high_range_inside"),
    ],
)
def test_calculate_monthly_income_score(
    monthly_income: int, score: int
) -> None:
    """Корректное начисление баллов за доход."""
    assert calculate_monthly_income_score(monthly_income) == score


@pytest.mark.parametrize(
    ("employment_type", "score"),
    [
        (FREELANCE, 1),
        (FULL_TIME, 3),
        (UNEMPLOYED, 0),
    ],
)
def test_calculate_employment_type_score(
    employment_type: EmploymentType, score: int
) -> None:
    """Корректное начисление баллов за тип занятости."""
    assert calculate_employment_type_score(employment_type) == score


@pytest.mark.parametrize(
    ("has_property", "score"),
    [
        pytest.param(True, 2, id="has_property"),
        pytest.param(False, 0, id="has_no_property"),
    ],
)
def test_calculate_has_property_score(
    has_property: bool, score: int
) -> None:
    """Корректное начисление баллов за наличие недвижимости."""
    assert calculate_has_property_score(has_property) == score


class TestCreditHistoryAgeScore:
    """Корректное начисление баллов за "возраст" истории."""

    def test_empty_history_record(self) -> None:
        """Пустая история — 0 баллов."""
        assert calculate_credit_history_age_score([]) == 0

    @pytest.mark.parametrize(
        ("days_ago", "score"),
        [
            pytest.param(365, 0, id="out_of_range"),
            pytest.param(366, 3, id="low_range_upper_boundary"),
        ],
    )
    def test_calculate_credit_history_age_score(
        self,
        credit_history_factory,
        days_ago: int,
        score: int,
    ) -> None:
        """Первый кредит > 1 года назад: +3 балла. Остальное - 0 баллов"""
        today = datetime.now(tz=UTC).date()
        record = credit_history_factory(
            issue_date=today - timedelta(days=days_ago)
        )

        assert calculate_credit_history_age_score([record]) == score

    def test_uses_earliest_credit_record(self, credit_history_factory) -> None:
        """Используется самая ранняя запись из истории."""
        today = datetime.now(tz=UTC).date()
        old_record = credit_history_factory(
            issue_date=today - timedelta(days=500)
        )
        new_record = credit_history_factory(
            issue_date=today - timedelta(days=30),
            close_date=today - timedelta(days=5),
        )

        assert calculate_credit_history_age_score(
            [new_record, old_record]
        ) == 3


class TestLastCreditAmountScore:
    """Корректное начисление баллов за сумму последнего кредита."""

    def test_empty_history(self) -> None:
        """Пустая история — 0 баллов."""
        assert calculate_last_credit_amount_score([]) == 0

    @pytest.mark.parametrize(
        ("amount", "score"),
        [
             pytest.param(0, 1, id="zero_amount"),
             pytest.param(49_999, 1, id="low_range_upper_boundary"),
             pytest.param(50_000, 2, id="middle_range_lower_boundary"),
             pytest.param(100_000, 2, id="middle_range_upper_boundary"),
             pytest.param(100_001, 3, id="high_range_lower_boundary"),
             pytest.param(150_000, 3, id="high_range_inside"),
        ],
    )
    def test_last_credit_amount_score(
        self,
        credit_history_factory,
        amount: int,
        score: int,
    ) -> None:
        """> 100 000 - +3 б.; 50 000–100 000 - +2б.; < 50 000 - +1б."""
        record = credit_history_factory(amount=amount)

        assert calculate_last_credit_amount_score([record]) == score

    def test_uses_latest_credit_record(self, credit_history_factory) -> None:
        """Используется самая последняя запись из истории."""
        today = datetime.now(tz=UTC).date()
        old_record = credit_history_factory(
            amount=10_000,
            issue_date=today - timedelta(days=300),
        )
        recent_record = credit_history_factory(
            amount=150_000,
            issue_date=today - timedelta(days=10),
            close_date=today - timedelta(days=1),
        )

        assert calculate_last_credit_amount_score(
            [old_record, recent_record]
        ) == 3


class TestCalculatePioneerScore:
    """Проверяют корректный подсчет итоговых баллов (для pioneer)."""

    def test_max_score(self, user_data_factory) -> None:
        """Максимально возможная сумма баллов (11)."""
        user_data = user_data_factory(
            age=28,
            monthly_income=50_000,
            employment_type=FULL_TIME,
            has_property=True,
        )

        assert calculate_pioneer_score(user_data) == 3 + 3 + 3 + 2

    def test_minimal_score(self, user_data_factory) -> None:
        """Минимально возможная сумма баллов (3)."""
        user_data = user_data_factory(
            age=18,
            monthly_income=10_000,
            employment_type=FREELANCE,
            has_property=False,
        )

        assert calculate_pioneer_score(user_data) == 1 + 1 + 1 + 0

    def test_middle_score(self, user_data_factory) -> None:
        """Средняя сумма баллов (7)."""
        user_data = user_data_factory(
            age=25,
            monthly_income=10_000,
            employment_type=FULL_TIME,
            has_property=True,
        )

        assert calculate_pioneer_score(user_data) == 1 + 1 + 3 + 2


class TestCalculateRepeaterScore:
    """Проверяют корректный подсчет итоговых баллов (для repeater)."""

    def test_minimal_repeater_score(
        self, user_data_factory, credit_history_factory
    ) -> None:
        """Минимально возможная сумма баллов (3+1)."""
        user_data = user_data_factory(
            age=18,
            monthly_income=10_000,
            employment_type=FREELANCE,
            has_property=False,
        )
        today = datetime.now(tz=UTC).date()
        record = credit_history_factory(
            amount=40_000,
            issue_date=today - timedelta(days=300),
        )

        assert calculate_repeater_score(user_data, [record]) == 4

    def test_max_repeater_score(
        self, user_data_factory, credit_history_factory
    ) -> None:
        """Максимально возможная сумма баллов (11+6)."""
        user_data = user_data_factory(
            age=28,
            monthly_income=50_000,
            employment_type=FULL_TIME,
            has_property=True,
        )
        today = datetime.now(tz=UTC).date()
        record = credit_history_factory(
            amount=150_000,
            issue_date=today - timedelta(days=370),
        )

        assert calculate_repeater_score(user_data, [record]) == 17
