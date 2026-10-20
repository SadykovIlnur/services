from app.constants import (
    ACCEPTED,
    CREDIT_PRODUCT_MIN_SCORES,
    FREELANCE,
    FULL_TIME,
    MIN_AGE,
    MIN_MONTHLY_INCOME,
    REJECTED,
    UNEMPLOYED,
)
from app.schemas.credit_client import UserData
from app.schemas.product import CreditProduct
from app.schemas.scoring import ScoringRequest, ScoringResponse


def instant_rejection(user_data: UserData) -> bool:
    """Немедленный отказ в скоринге."""
    return (
        user_data.age < MIN_AGE
        or user_data.monthly_income < MIN_MONTHLY_INCOME
        or user_data.employment_type == UNEMPLOYED
    )


def calculate_age_score(age: int) -> int:
    """Начисление баллов за возраст."""
    if 18 <= age <= 25:
        return 1
    if 26 <= age <= 40:
        return 3
    if age > 40:
        return 2
    return 0


def calculate_monthly_income_score(monthly_income: int) -> int:
    """Начисление баллов за доход."""
    if 10_000 <= monthly_income <= 29_999:
        return 1
    if 30_000 <= monthly_income <= 49_999:
        return 2
    if monthly_income >= 50_000:
        return 3
    return 0


def calculate_employment_type_score(employment_type: str) -> int:
    """Начисление баллов за тип занятости."""
    if employment_type == FREELANCE:
        return 1
    if employment_type == FULL_TIME:
        return 3
    return 0


def calculate_has_property_score(has_property: bool) -> int:
    """Начисление баллов за наличие недвижимости."""
    if has_property:
        return 2
    return 0


def calculate_score(user: UserData) -> int:
    """Начисление итоговых баллов."""
    return (
        calculate_age_score(user.age)
        + calculate_monthly_income_score(user.monthly_income)
        + calculate_employment_type_score(user.employment_type)
        + calculate_has_property_score(user.has_property)
    )


def select_product(
    products: list[CreditProduct], score: int
) -> CreditProduct | None:
    """Выбор финального продукта по набранным баллам."""
    best_product = None
    best_score = -1
    for product in products:
        product_score = CREDIT_PRODUCT_MIN_SCORES.get(product.name)
        if product_score is None:
            continue
        if product_score <= score and product_score > best_score:
            best_product = product
            best_score = product_score
    return best_product


async def scoring(request: ScoringRequest) -> ScoringResponse:
    """Выполняет скоринг и возвращает решение."""
    credit_client = request.user_data

    if instant_rejection(credit_client):
        return ScoringResponse(decision=REJECTED, product=None)

    credit_client_score = calculate_score(credit_client)
    product = select_product(request.products, credit_client_score)

    if product is None:
        return ScoringResponse(decision=REJECTED, product=None)
    return ScoringResponse(decision=ACCEPTED, product=product)
