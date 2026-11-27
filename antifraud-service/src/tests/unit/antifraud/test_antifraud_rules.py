from datetime import timedelta

import pytest

from app.constants import (
    CLOSED,
    FREELANCE,
    FULL_TIME,
    MAX_ATTEMPTS_COUNT,
    MIN_AGE,
    MIN_MONTHLY_INCOME,
    MIN_SUSPICIOUS_INCOME,
    OPEN,
    UNEMPLOYED,
    RejectionReason,
)
from tests.helpers import today


class TestB1Rule:
    """Корректная работа ф-ии b1_under_age."""

    def test_b1_rejects(
        self, base_checks, data_service_profile_factory
    ) -> None:
        """B1: возраст ниже MIN_AGE -> отказ."""
        profile = data_service_profile_factory(age=MIN_AGE - 1)

        assert (
            base_checks._b1_under_age(profile)
            == RejectionReason.AGE_BELOW_MINIMUM.value
        )

    def test_b1_boundary(
        self, base_checks, data_service_profile_factory
    ) -> None:
        """B1: возраст ровно MIN_AGE -> passed."""
        profile = data_service_profile_factory(age=MIN_AGE)

        assert base_checks._b1_under_age(profile) is None


class TestB2Rule:
    """Корректная работа ф-ии b2_under_min_monthly_income."""

    def test_b2_rejects(
        self, base_checks, data_service_profile_factory
    ) -> None:
        """B2: доход ниже MIN_MONTHLY_INCOME -> отказ."""
        profile = data_service_profile_factory(
            monthly_income=MIN_MONTHLY_INCOME - 1
        )

        assert (
            base_checks._b2_under_min_monthly_income(profile)
            == RejectionReason.MONTHLY_INCOME_BELOW_MINIMUM.value
        )

    def test_b2_boundary(
        self, base_checks, data_service_profile_factory
    ) -> None:
        """B2: доход ровно MIN_MONTHLY_INCOME -> passed."""
        profile = data_service_profile_factory(
            monthly_income=MIN_MONTHLY_INCOME
        )

        assert base_checks._b2_under_min_monthly_income(profile) is None


class TestB3Rule:
    """Корректная работа ф-ии b3_unemployed_status."""

    def test_b3_rejects(
        self, base_checks, data_service_profile_factory
    ) -> None:
        """B3: тип занятости unemployed -> отказ."""
        profile = data_service_profile_factory(employment_type=UNEMPLOYED)

        assert (
            base_checks._b3_unemployed_status(profile)
            == RejectionReason.UNEMPLOYED_TYPE.value
        )

    @pytest.mark.parametrize("employment_type", [FULL_TIME, FREELANCE])
    def test_b3_passed_employed(
        self, base_checks, data_service_profile_factory, employment_type
    ) -> None:
        """B3: тип занятости не unemployed -> passed."""
        profile = data_service_profile_factory(employment_type=employment_type)

        assert base_checks._b3_unemployed_status(profile) is None


class TestP1Rule:
    """Корректная работа ф-ии p1_exceeding_daily_attempts."""

    def test_p1_rejects(self, pioneer_checks) -> None:
        """P1: превышение MAX_ATTEMPTS_COUNT -> отказ."""
        assert (
            pioneer_checks._p1_exceeding_daily_attempts(MAX_ATTEMPTS_COUNT + 1)
            == RejectionReason.DAILY_ATTEMPTS_EXCEEDING.value.format(
                count=MAX_ATTEMPTS_COUNT + 1
            )
        )

    @pytest.mark.parametrize("count", [0, MAX_ATTEMPTS_COUNT])
    def test_p1_daily_attempts(self, count: int, pioneer_checks) -> None:
        """P1: не превышение MAX_ATTEMPTS_COUNT."""
        assert pioneer_checks._p1_exceeding_daily_attempts(count) is None


class TestP2Rule:
    """Корректная работа ф-ии p2_property_with_low_income."""

    def test_p2_rejects(
        self, data_service_profile_factory, pioneer_checks
    ) -> None:
        """P2: недвижимость при доходе ниже MIN_SUSPICIOUS_INCOME -> отказ."""
        profile = data_service_profile_factory(
            has_property=True,
            monthly_income=MIN_SUSPICIOUS_INCOME - 1,
        )

        assert (
            pioneer_checks._p2_property_with_low_income(profile)
            == RejectionReason.PROPERTY_WITH_LOW_INCOME.value
        )

    def test_p2_boundary(
        self, data_service_profile_factory, pioneer_checks
    ) -> None:
        """
        P2: доход ровно MIN_SUSPICIOUS_INCOME при недвижимости -> passed.
        """
        profile = data_service_profile_factory(
            has_property=True,
            monthly_income=MIN_SUSPICIOUS_INCOME,
        )

        assert pioneer_checks._p2_property_with_low_income(profile) is None

    def test_p2_passed_without_property(
        self, data_service_profile_factory, pioneer_checks
    ) -> None:
        """P2: без недвижимости -> правило не срабатывает."""
        profile = data_service_profile_factory(
            has_property=False,
            monthly_income=MIN_MONTHLY_INCOME,
        )

        assert pioneer_checks._p2_property_with_low_income(profile) is None


class TestR1Rule:
    """Корректная работа ф-ии r1_overdue_loans."""

    def test_r1_empty_history(self, repeater_checks) -> None:
        """R1: пустая кредитная история -> passed."""
        assert repeater_checks._r1_overdue_loans([]) is None

    def test_r1_closed_loan(
        self, credit_history_factory, repeater_checks
    ) -> None:
        """R1: займ закрыт вовремя -> passed."""
        record = credit_history_factory(
            issue_date=today() - timedelta(days=100),
            term_days=30,
            status=CLOSED,
            close_date=today() - timedelta(days=75),
        )

        assert repeater_checks._r1_overdue_loans([record]) is None

    def test_r1_open_loan_not_overdue(
        self, credit_history_factory, repeater_checks
    ) -> None:
        """R1: открытый займ в пределах срока -> passed."""
        record = credit_history_factory(
            issue_date=today(),
            term_days=30,
            status=OPEN,
            close_date=None,
        )

        assert repeater_checks._r1_overdue_loans([record]) is None

    def test_r1_open_loan_overdue(
        self, credit_history_factory, repeater_checks
    ) -> None:
        """R1: открытый займ с истёкшим сроком -> отказ."""
        record = credit_history_factory(
            issue_date=today() - timedelta(days=10),
            term_days=5,
            status=OPEN,
            close_date=None,

        )

        assert (
            repeater_checks._r1_overdue_loans([record])
            == RejectionReason.OVERDUE_LOAN.value
        )

    def test_r1_closed_loan_overdue(
        self, credit_history_factory, repeater_checks
    ) -> None:
        """R1: просроченный закрытый займ -> отказ."""
        record = credit_history_factory(
            issue_date=today() - timedelta(days=100),
            term_days=30,
            close_date=today() - timedelta(days=60),
        )

        assert (
            repeater_checks._r1_overdue_loans([record])
            == RejectionReason.OVERDUE_LOAN.value
        )


class TestR21Rule:
    """Корректная работа ф-ии r2_1_rapid_income_growth."""

    def test_r2_1_rejects_boundary(
        self,
        data_service_profile_factory,
        repeater_checks,
    ) -> None:
        """R2.1: рост дохода ≥ INCOME_GROWTH_MULTIPLIER -> отказ."""
        previous_profile = data_service_profile_factory(monthly_income=45_000)
        current_profile = data_service_profile_factory(monthly_income=90_000)

        assert (
            repeater_checks._r2_1_rapid_income_growth(
                current_profile, previous_profile
            )
            == RejectionReason.SUSPICIOUS_INCOME_INCREASING.value.format(
                percent=100.0
            )
        )

    def test_r2_1_passed(
        self,
        data_service_profile_factory,
        repeater_checks,
    ) -> None:
        """R2.1: рост дохода < INCOME_GROWTH_MULTIPLIER -> None."""
        previous_profile = data_service_profile_factory(monthly_income=45_000)
        current_profile = data_service_profile_factory(monthly_income=80_000)

        assert repeater_checks._r2_1_rapid_income_growth(
            current_profile, previous_profile
        ) is None

    def test_r2_1_ignores_zero_income(
        self,
        data_service_profile_factory,
        repeater_checks,
    ) -> None:
        """R2.1: при нулевом прошлом доходе проверка не выполняется."""
        previous_profile = data_service_profile_factory(monthly_income=0)
        current_profile = data_service_profile_factory(monthly_income=90_000)

        assert repeater_checks._r2_1_rapid_income_growth(
            current_profile, previous_profile
        ) is None


class TestR22Rule:
    """Корректная работа ф-ии r2_2_income_drop."""

    def test_r2_2_rejects_boundary(
        self,
        data_service_profile_factory,
        repeater_checks,
    ) -> None:
        """R2.2: падение дохода более чем в INCOME_FALL_MULTIPLIER -> отказ."""
        previous_profile = data_service_profile_factory(monthly_income=45_000)
        current_profile = data_service_profile_factory(monthly_income=22_500)

        assert (
            repeater_checks._r2_2_income_drop(
                current_profile, previous_profile
            )
            == RejectionReason.CRITICAL_INCOME_DECREASING.value.format(
                percent=50.0
            )
        )

    def test_r2_2_passed(
        self,
        data_service_profile_factory,
        repeater_checks,
    ) -> None:
        """R2.2: падение дохода < INCOME_FALL_MULTIPLIER -> None."""
        previous_profile = data_service_profile_factory(monthly_income=45_000)
        current_profile = data_service_profile_factory(monthly_income=30_000)

        assert repeater_checks._r2_2_income_drop(
            current_profile, previous_profile
        ) is None

    def test_r2_2_ignores_zero_income(
        self,
        data_service_profile_factory,
        repeater_checks,
    ) -> None:
        """R2.2: при нулевом прошлом доходе проверка не выполняется."""
        previous_profile = data_service_profile_factory(monthly_income=0)
        current_profile = data_service_profile_factory(monthly_income=90_000)

        assert repeater_checks._r2_2_income_drop(
            current_profile, previous_profile
        ) is None


class TestR23Rule:
    """Корректная работа ф-ии r2_3_employment_change."""

    @pytest.mark.parametrize("new_employment_type", [FREELANCE, UNEMPLOYED])
    def test_r2_3_rejects(
        self,
        data_service_profile_factory,
        new_employment_type: str,
        repeater_checks,
    ) -> None:
        """R2.3: full_time -> freelance/unemployed -> отказ."""
        previous_profile = data_service_profile_factory(
            employment_type=FULL_TIME
        )
        current_profile = data_service_profile_factory(
            employment_type=new_employment_type
        )

        assert (
            repeater_checks._r2_3_employment_change(
                current_profile, previous_profile
            )
            == RejectionReason.EMPLOYMENT_CHANGING.value.format(
                employment_type=new_employment_type
            )
        )

    def test_r2_3_ignores_previous_non_full_time(
        self,
        data_service_profile_factory,
        repeater_checks,
    ) -> None:
        """R2.3: если прошлый тип не full_time, правило не срабатывает."""
        previous_profile = data_service_profile_factory(
            employment_type=UNEMPLOYED
        )
        current_profile = data_service_profile_factory(
            employment_type=FREELANCE
        )

        assert repeater_checks._r2_3_employment_change(
            current_profile, previous_profile
        ) is None

    def test_r2_3_ignores_same_employment(
        self,
        data_service_profile_factory,
        repeater_checks,
    ) -> None:
        """R2.3: тот же тип занятости -> passed."""
        previous_profile = data_service_profile_factory(
            employment_type=FULL_TIME
        )
        current_profile = data_service_profile_factory(
            employment_type=FULL_TIME
        )

        assert repeater_checks._r2_3_employment_change(
            current_profile, previous_profile
        ) is None


class TestPioneerAntifraudCheck:
    """Корректная работа ф-ии check."""

    def test_passed_with_valid_data(
        self, pioneer_checks, user_data_factory
    ) -> None:
        """Валидный запрос."""
        user_data = user_data_factory()

        assert pioneer_checks.check(user_data, attempts_count=1) == []

    def test_rejected_with_multiple_reasons(
        self, pioneer_checks, user_data_factory
    ) -> None:
        """Несколько причин в порядке проверок."""
        user_data = user_data_factory(
            age=17,
            monthly_income=5_000,
            employment_type=UNEMPLOYED,
            has_property=True,
        )

        reasons = pioneer_checks.check(user_data, attempts_count=4)

        assert reasons == [
            RejectionReason.AGE_BELOW_MINIMUM.value,
            RejectionReason.MONTHLY_INCOME_BELOW_MINIMUM.value,
            RejectionReason.UNEMPLOYED_TYPE.value,
            RejectionReason.DAILY_ATTEMPTS_EXCEEDING.value.format(count=4),
            RejectionReason.PROPERTY_WITH_LOW_INCOME.value,
        ]


class TestRepeaterAntifraudCheck:
    """Корректная работа ф-ии check."""

    def test_repeater_passed_with_valid_data(
        self,
        repeater_checks,
        data_service_profile_factory,
    ) -> None:
        """Валидный запрос."""
        profile = data_service_profile_factory()

        assert repeater_checks.check(profile, profile, []) == []

    def test_repeater_rejected_with_multiple_reasons(
        self,
        repeater_checks,
        data_service_profile_factory,
        credit_history_factory,
    ) -> None:
        """Несколько причин в порядке проверок."""
        previous_profile = data_service_profile_factory(
            monthly_income=5_000,
            employment_type=FULL_TIME,
        )
        current_profile = data_service_profile_factory(
            monthly_income=5_000,
            employment_type=UNEMPLOYED,
        )
        credit_history = [
            credit_history_factory(
                issue_date=today() - timedelta(days=20),
                term_days=5,
                status=OPEN,
                close_date=None,
            )
        ]

        reasons = repeater_checks.check(
            current_profile, previous_profile, credit_history
        )

        assert reasons == [
            RejectionReason.MONTHLY_INCOME_BELOW_MINIMUM.value,
            RejectionReason.UNEMPLOYED_TYPE.value,
            RejectionReason.OVERDUE_LOAN.value,
            RejectionReason.EMPLOYMENT_CHANGING.value.format(
                employment_type=UNEMPLOYED
            ),
        ]


class TestIsProfileChangeRecently:
    """Корректная работа ф-ии _is_profile_change_recently."""

    def test_empty_history(self, repeater_checks) -> None:
        """Пустая история; False."""
        assert repeater_checks._is_profile_change_recently([]) is False

    def test_recent_history(
        self, repeater_checks, credit_history_factory,
    ) -> None:
        """История в пределах PROFILE_CHANGE_DAYS; True."""
        history = [
            credit_history_factory(
                issue_date=today(),
                status=OPEN,
                close_date=None,
            )
        ]

        assert repeater_checks._is_profile_change_recently(history) is True

    def test_old_history(
        self, repeater_checks, credit_history_factory,
    ) -> None:
        """История старше PROFILE_CHANGE_DAYS; False."""
        history = [
            credit_history_factory(issue_date=today() - timedelta(days=100))
        ]

        assert repeater_checks._is_profile_change_recently(history) is False


class TestR2ProfileChanges:
    """Корректная работа ф-ии _r2_profile_changes."""

    def test_old_history_returns_empty(
        self,
        credit_history_factory,
        data_service_profile_factory,
        repeater_checks,
    ) -> None:
        """Старая история; пустой список."""
        credit_history = [
            credit_history_factory(issue_date=today() - timedelta(days=100))
        ]
        previous_profile = data_service_profile_factory(
            employment_type=FULL_TIME
        )
        current_profile = data_service_profile_factory(
            employment_type=UNEMPLOYED
        )

        assert (
            repeater_checks._r2_profile_changes(
                current_profile, previous_profile, credit_history
            )
            == []
        )

    def test_recent_history_runs_checks(
        self,
        credit_history_factory,
        data_service_profile_factory,
        repeater_checks,
    ) -> None:
        """Новая история; выполняется проверка."""
        new_employment_type = UNEMPLOYED
        credit_history = [
            credit_history_factory(
                issue_date=today(),
                status=OPEN,
                close_date=None,
            )
        ]
        previous_profile = data_service_profile_factory(
            employment_type=FULL_TIME
        )
        current_profile = data_service_profile_factory(
            employment_type=new_employment_type
        )

        result = repeater_checks._r2_profile_changes(
            current_profile, previous_profile, credit_history
        )

        assert result == [
            None,
            None,
            RejectionReason.EMPLOYMENT_CHANGING.value.format(
                employment_type=new_employment_type
            ),

        ]
