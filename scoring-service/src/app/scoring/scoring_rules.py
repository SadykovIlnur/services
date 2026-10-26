from collections.abc import Sequence
from datetime import UTC, datetime

from app.constants import (
    AGE_SCORES,
    CREDIT_HISTORY_AGE_SCORES,
    EMPLOYMENT_TYPE_SCORES,
    HAS_PROPERTY_SCORES,
    LAST_CREDIT_AMOUNT_SCORES,
    MONTHLY_INCOME_SCORES,
    EmploymentType,
)
from app.schemas.credit_client import UserData
from app.schemas.credit_history import CreditHistory


ScoreRange = tuple[int, int | None, int]


def _universe_scoring_scheme(value: int, ranges: Sequence[ScoreRange]) -> int:
    """Общая схема начисления баллов."""
    for lower, upper, score in ranges:
        if value < lower:
            continue
        if upper is not None and value > upper:
            continue
        return score
    return 0


def calculate_age_score(age: int) -> int:
    """Начисление баллов за возраст."""
    return _universe_scoring_scheme(age, AGE_SCORES)


def calculate_monthly_income_score(monthly_income: int) -> int:
    """Начисление баллов за доход."""
    return _universe_scoring_scheme(monthly_income, MONTHLY_INCOME_SCORES)


def calculate_employment_type_score(employment_type: EmploymentType) -> int:
    """Начисление баллов за тип занятости."""
    return EMPLOYMENT_TYPE_SCORES.get(employment_type, 0)


def calculate_has_property_score(has_property: bool) -> int:
    """Начисление баллов за наличие недвижимости."""
    return HAS_PROPERTY_SCORES[has_property]


def calculate_credit_history_age_score(
    credit_history: list[CreditHistory],
) -> int:
    """Начисление баллов за «возраст» первой кредитной записи."""
    if not credit_history:
        return 0

    first_credit = min(credit_history, key=lambda record: record.issue_date)
    today = datetime.now(tz=UTC).date()
    days_since_first_credit = (today - first_credit.issue_date).days

    return _universe_scoring_scheme(
        days_since_first_credit, CREDIT_HISTORY_AGE_SCORES
    )


def calculate_last_credit_amount_score(
    credit_history: list[CreditHistory],
) -> int:
    """Начисление баллов за сумму последней кредитной записи."""
    if not credit_history:
        return 0

    last_credit = max(credit_history, key=lambda record: record.issue_date)
    return _universe_scoring_scheme(
        last_credit.amount, LAST_CREDIT_AMOUNT_SCORES
    )


def calculate_pioneer_score(user_data: UserData) -> int:
    """Начисление итоговых баллов (pioneer)."""
    return (
        calculate_age_score(user_data.age)
        + calculate_monthly_income_score(user_data.monthly_income)
        + calculate_employment_type_score(user_data.employment_type)
        + calculate_has_property_score(user_data.has_property)
    )


def calculate_repeater_score(
    user_data: UserData,
    credit_history: list[CreditHistory],
) -> int:
    """Начисление итоговых баллов (repeater)."""
    return (
        calculate_age_score(user_data.age)
        + calculate_monthly_income_score(user_data.monthly_income)
        + calculate_employment_type_score(user_data.employment_type)
        + calculate_has_property_score(user_data.has_property)
        + calculate_credit_history_age_score(credit_history)
        + calculate_last_credit_amount_score(credit_history)
    )
