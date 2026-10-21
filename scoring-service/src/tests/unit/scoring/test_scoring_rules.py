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
    calculate_pioner_score,
    calculate_repeater_score,
)


@pytest.mark.parametrize(
    ("age", "score"),
    [
        (0, 0),
        (1, 0),
        (17, 0),
        (18, 1),
        (19, 1),
        (25, 1),
        (26, 3),
        (39, 3),
        (40, 3),
        (41, 2),
        (119, 2),
        (120, 2),
    ],
)
def test_calculate_age_score(age: int, score: int) -> None:
    """Корректное начисление баллов за возраст."""
    assert calculate_age_score(age) == score


@pytest.mark.parametrize(
    ("monthly_income", "score"),
    [
        (0, 0),
        (9_999, 0),
        (10_000, 1),
        (15_000, 1),
        (29_999, 1),
        (30_000, 2),
        (35_000, 2),
        (49_999, 2),
        (50_000, 3),
        (1_000_000, 3),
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
    [(True, 2), (False, 0)],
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
            (300, 0),
            (400, 3),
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
            issue_date=today - timedelta(days=30)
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
            (0, 1),
            (49_999, 1),
            (50_000, 2),
            (100_000, 2),
            (100_001, 3),
            (150_000, 3),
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
        assert calculate_pioner_score(user_data) == 3 + 3 + 3 + 2

    def test_minimal_score(self, user_data_factory) -> None:
        """Минимально возможная сумма баллов (3)."""
        user_data = user_data_factory(
            age=18,
            monthly_income=10_000,
            employment_type=FREELANCE,
            has_property=False,
        )
        assert calculate_pioner_score(user_data) == 1 + 1 + 1 + 0

    def test_middle_score(self, user_data_factory) -> None:
        """Средняя сумма баллов (7)."""
        user_data = user_data_factory(
            age=25,
            monthly_income=10_000,
            employment_type=FULL_TIME,
            has_property=True,
        )
        assert calculate_pioner_score(user_data) == 1 + 1 + 3 + 2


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
