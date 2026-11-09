from datetime import date
from typing import Any

from app.constants import CLOSED, FULL_TIME, PRIME_CREDIT
from app.schemas.loan_history import LoanHistory
from app.schemas.profile import Profile
from tests.constants import VALID_LOAN_ID

_DICT_DATE_FIELDS = ("issue_date", "close_date")


def make_profile(**overrides: Any) -> dict[str, Any]:
    """Формирует словарь с данными профиля для запросов."""
    profile: dict[str, Any] = {
        "age": 25,
        "monthly_income": 50_000,
        "employment_type": FULL_TIME,
        "has_property": False,
    }
    profile.update(overrides)
    return profile


def make_loan_entry(
    loan_id: str = "loan_79999999999_20250101120000",
    *,
    partial: bool = False,
    **overrides: Any,
) -> dict[str, Any]:
    """
    Формирует словарь с данными loan_entry для запросов.
    - partial=False — все поля заполнены.
    - partial=True — заполнен только `loan_id`.
    """
    if partial:
        loan_entry: dict[str, Any] = {"loan_id": loan_id}
    else:
        loan_entry = {
            "loan_id": loan_id,
            "product_name": PRIME_CREDIT,
            "amount": 100_000,
            "issue_date": "2025-01-01",
            "term_days": 90,
            "status": CLOSED,
            "close_date": "2025-06-01",
        }
    loan_entry.update(overrides)
    return loan_entry


def make_user_data(
    phone: str,
    *,
    profile: dict[str, Any] | None = None,
    loan_entry: dict[str, Any] | None = None,
    **extra: Any,
) -> dict[str, Any]:
    """Формирует тело запроса к /user-data."""
    user_data: dict[str, Any] = {"phone": phone}
    if profile is not None:
        user_data["profile"] = profile
    if loan_entry is not None:
        user_data["loan_entry"] = loan_entry
    user_data.update(extra)
    return user_data


def make_profile_obj(**overrides: Any) -> Profile:
    """Формирует объект Profile (для наполнения хранилища)."""
    return Profile.model_validate(make_profile(**overrides))


def make_loan_obj(
    loan_id: str = VALID_LOAN_ID, **overrides: Any
) -> LoanHistory:
    """Формирует полный объект LoanHistory (для наполнения хранилища)."""
    overrides.pop("partial", None)
    return LoanHistory.model_validate(
        make_loan_entry(loan_id, **overrides)
    )


def _make_loan(loan_id: str, **overrides: Any) -> LoanHistory:
    data = make_loan_entry(loan_id, **overrides)
    for field in _DICT_DATE_FIELDS:
        value = data.get(field)
        if isinstance(value, str):
            data[field] = date.fromisoformat(value)
    return LoanHistory(**data)
