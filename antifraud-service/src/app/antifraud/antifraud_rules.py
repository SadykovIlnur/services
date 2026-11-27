from datetime import UTC, date, datetime, timedelta

from app.constants import (
    FREELANCE,
    FULL_TIME,
    INCOME_FALL_MULTIPLIER,
    INCOME_GROWTH_MULTIPLIER,
    MAX_ATTEMPTS_COUNT,
    MIN_AGE,
    MIN_MONTHLY_INCOME,
    MIN_SUSPICIOUS_INCOME,
    OPEN,
    PROFILE_CHANGE_DAYS,
    UNEMPLOYED,
    RejectionReason,
)
from app.schemas.credit_client import DataServiceProfile, UserData
from app.schemas.credit_history import CreditHistory


class BaseAntifraudChecks:
    """Базовые антифрод-проверки для всех клиентов."""

    def _common_checks(self, profile: DataServiceProfile) -> list[str | None]:
        """Общие проверки: B1, B2, B3."""
        return [
            self._b1_under_age(profile),
            self._b2_under_min_monthly_income(profile),
            self._b3_unemployed_status(profile),
        ]

    def _b1_under_age(self, profile: DataServiceProfile) -> str | None:
        """Код B1: Минимальный возраст. Правило: age ≥ MIN_AGE."""
        if profile.age < MIN_AGE:
            return RejectionReason.AGE_BELOW_MINIMUM.value
        return None

    def _b2_under_min_monthly_income(
        self, profile: DataServiceProfile
    ) -> str | None:
        """
        Код B2: Минимальный доход.
        Правило: monthly_income ≥ MIN_MONTHLY_INCOME.
        """
        if profile.monthly_income < MIN_MONTHLY_INCOME:
            return RejectionReason.MONTHLY_INCOME_BELOW_MINIMUM.value
        return None

    def _b3_unemployed_status(self, profile: DataServiceProfile) -> str | None:
        """Код B3: Статус занятости. Правило: employment_type != unemployed."""
        if profile.employment_type == UNEMPLOYED:
            return RejectionReason.UNEMPLOYED_TYPE.value
        return None


class PioneerAntifraudChecks(BaseAntifraudChecks):
    """Антифрод-проверки для pioneer-клиента. Правила: B1, B2, B3, P1, P2."""

    def check(self, user_data: UserData, attempts_count: int) -> list[str]:
        """Запускает все проверки и возвращает причины отказа."""
        results = [
            *self._common_checks(user_data),
            self._p1_exceeding_daily_attempts(attempts_count),
            self._p2_property_with_low_income(user_data),
        ]
        return [reason for reason in results if reason is not None]

    def _p1_exceeding_daily_attempts(self, attempts_count: int) -> str | None:
        """
        Код P1: Лимит заявок за 24 часа.
        Правило: число заявок > MAX_ATTEMPTS_COUNT заявок
        по номеру телефона за последние 24 часа -> отказ.
        """
        if attempts_count > MAX_ATTEMPTS_COUNT:
            return RejectionReason.DAILY_ATTEMPTS_EXCEEDING.value.format(
                count=attempts_count
            )
        return None

    def _p2_property_with_low_income(
        self, profile: DataServiceProfile
    ) -> str | None:
        """
        Код P2: Недвижимость при низком доходе.
        Правило: has_property = true и
        monthly_income < MIN_SUSPICIOUS_INCOME -> отказ.
        """
        if (
            profile.has_property
            and profile.monthly_income < MIN_SUSPICIOUS_INCOME
        ):
            return RejectionReason.PROPERTY_WITH_LOW_INCOME.value
        return None


class RepeaterAntifraudChecks(BaseAntifraudChecks):
    """Антифрод-проверки для repeater-клиента. Правила: B1, B2, B3, R1, R2."""

    def check(
        self,
        current_profile: DataServiceProfile,
        previous_profile: DataServiceProfile,
        credit_history: list[CreditHistory],
    ) -> list[str]:
        """Запускает все проверки и возвращает причины отказа."""
        results = [
            *self._common_checks(current_profile),
            self._r1_overdue_loans(credit_history),
            *self._r2_profile_changes(
                current_profile, previous_profile, credit_history
            ),
        ]
        return [reason for reason in results if reason is not None]

    def _is_overdue(self, record: CreditHistory, today: date) -> bool:
        """Проверка просроченности займа."""
        deadline = record.issue_date + timedelta(days=record.term_days)
        if record.status == OPEN:
            return today > deadline
        if record.close_date is None:
            return False
        return record.close_date > deadline

    def _r1_overdue_loans(
        self, credit_history: list[CreditHistory]
    ) -> str | None:
        """
        Код R1: Просроченные платежи.
        Правило: Если в кредитной истории есть
        хотя бы один просроченный займ -> отказ.
        """
        today = datetime.now(tz=UTC).date()
        for record in credit_history:
            if self._is_overdue(record, today):
                return RejectionReason.OVERDUE_LOAN.value
        return None

    def _is_profile_change_recently(
        self, credit_history: list[CreditHistory]
    ) -> bool:
        """Сравнение с профилем из последнего (по дате) кредита.
        Проверка применяется, если разница между датой заявки
        и датой последнего кредита ≤ PROFILE_CHANGE_DAYS дней.
        """
        if not credit_history:
            return False
        today = datetime.now(tz=UTC).date()
        last_record = max(credit_history, key=lambda record: record.issue_date)
        return (today - last_record.issue_date).days <= PROFILE_CHANGE_DAYS

    def _r2_profile_changes(
        self,
        current_profile: DataServiceProfile,
        previous_profile: DataServiceProfile,
        credit_history: list[CreditHistory],
    ) -> list[str | None]:
        """
        Проверки кодов R2.*.
        """
        if not self._is_profile_change_recently(credit_history):
            return []
        return [
            self._r2_1_rapid_income_growth(current_profile, previous_profile),
            self._r2_2_income_drop(current_profile, previous_profile),
            self._r2_3_employment_change(current_profile, previous_profile),
        ]

    def _r2_1_rapid_income_growth(
        self,
        current_profile: DataServiceProfile,
        previous_profile: DataServiceProfile,
    ) -> str | None:
        """
        Код R2.1: Резкое изменение данных профиля.
        Правило: Текущий доход ≥ INCOME_GROWTH_MULTIPLIER * прошлый -> отказ.
        """
        if previous_profile.monthly_income <= 0:
            return None
        if (
            current_profile.monthly_income
            >= previous_profile.monthly_income * INCOME_GROWTH_MULTIPLIER
        ):
            percent = round(
                (
                    current_profile.monthly_income
                    - previous_profile.monthly_income
                )
                * 100
                / previous_profile.monthly_income,
                2,
            )
            return RejectionReason.SUSPICIOUS_INCOME_INCREASING.value.format(
                percent=percent
            )
        return None

    def _r2_2_income_drop(
        self,
        current_profile: DataServiceProfile,
        previous_profile: DataServiceProfile,
    ) -> str | None:
        """
        Код R2.2: Резкое изменение данных профиля.
        Правило: Текущий доход ≤ INCOME_FALL_MULTIPLIER * прошлый -> отказ.
        """
        if previous_profile.monthly_income <= 0:
            return None
        if (
            current_profile.monthly_income
            <= previous_profile.monthly_income * INCOME_FALL_MULTIPLIER
        ):
            percent = round(
                (
                    previous_profile.monthly_income
                    - current_profile.monthly_income
                )
                * 100
                / previous_profile.monthly_income,
                2,
            )
            return RejectionReason.CRITICAL_INCOME_DECREASING.value.format(
                percent=percent
            )
        return None

    def _r2_3_employment_change(
        self,
        current_profile: DataServiceProfile,
        previous_profile: DataServiceProfile,
    ) -> str | None:
        """
        Код R2.3: Резкое изменение данных профиля.
        Правило: Изменение employment_type с full_time на
        freelance или unemployed -> отказ.
        """
        if previous_profile.employment_type != FULL_TIME:
            return None
        if current_profile.employment_type not in (FREELANCE, UNEMPLOYED):
            return None
        return RejectionReason.EMPLOYMENT_CHANGING.value.format(
            employment_type=current_profile.employment_type
        )
