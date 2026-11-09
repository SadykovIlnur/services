from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import cast

from app.constants import CreditStatus, EmploymentType
from app.models.loan import Loan
from app.models.product import Product
from app.models.profile import Profile as ProfileModel
from app.schemas.loan_history import LoanHistory
from app.schemas.product import ProductResponse
from app.schemas.profile import Profile


@dataclass
class ProfileStorage:
    """Данные клиента: профиль и кредитная история."""

    profile: Profile
    history: list[LoanHistory]


def date_to_datetime(value: date) -> datetime:
    """Преобразует дату в datetime."""
    return datetime(value.year, value.month, value.day, tzinfo=UTC)


def profile_model_to_schema(profile: ProfileModel) -> Profile:
    """Преобразует ORM-модель профиля в Pydantic-схему."""
    return Profile(
        age=profile.age,
        monthly_income=profile.monthly_income,
        employment_type=cast(EmploymentType, profile.employment_type_name),
        has_property=profile.has_property,
    )


def loan_history_model_to_schema(loan: Loan) -> LoanHistory:
    """Преобразует ORM-модель займа в Pydantic-схему."""
    return LoanHistory(
        loan_id=loan.loan_id,
        product_name=loan.product_name,
        amount=loan.amount,
        issue_date=loan.issue_date.date(),
        term_days=loan.term_days,
        status=cast(CreditStatus, loan.status_name),
        close_date=loan.close_date.date() if loan.close_date else None,
    )


def make_profile_schema(profile: ProfileModel) -> ProfileStorage:
    """Преобразует ORM-модель данных клиента в схему."""
    return ProfileStorage(
        profile=profile_model_to_schema(profile),
        history=[loan_history_model_to_schema(loan) for loan in profile.loans],
    )


def product_model_to_schema(product: Product) -> ProductResponse:
    """Преобразует ORM-модель продукта в Pydantic-схему."""
    return ProductResponse(
        name=product.name,
        max_amount=product.max_amount,
        term_days=product.term_days,
        interest_rate_daily=product.interest_rate_daily,
    )
