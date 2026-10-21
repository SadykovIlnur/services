from app.constants import (
    ACCEPTED,
    MIN_AGE,
    MIN_MONTHLY_INCOME,
    OPEN,
    OVERDUE_PAYMENT_DAYS,
    PIONEER_CREDIT_PRODUCT_MIN_SCORES,
    REJECTED,
    REPEATER_CREDIT_PRODUCT_MIN_SCORES,
    UNEMPLOYED,
)
from app.schemas.credit_client import UserData
from app.schemas.credit_history import CreditHistory
from app.schemas.product import CreditProduct
from app.schemas.scoring import ScoringResponse
from app.scoring.scoring_rules import (
    calculate_pioner_score,
    calculate_repeater_score,
)


def instant_rejection_peoneer(user_data: UserData) -> bool:
    """Немедленный отказ в скоринге (peoneer)."""
    return (
        user_data.age < MIN_AGE
        or user_data.monthly_income < MIN_MONTHLY_INCOME
        or user_data.employment_type == UNEMPLOYED
    )


def instant_rejection_repeater(
    user_data: UserData,
    credit_history: list[CreditHistory],
) -> bool:
    """Немедленный отказ в скоринге (repeater)."""
    if user_data.age < MIN_AGE:
        return True

    for record in credit_history:
        if record.status == OPEN:
            return True
        if record.close_date is None:
            return True
        if (record.close_date - record.issue_date).days > (
            record.term_days + OVERDUE_PAYMENT_DAYS
        ):
            return True
    return False


def select_product(
    products: list[CreditProduct],
    score: int,
    credit_products_min_scores: dict[str, int],
) -> CreditProduct | None:
    """Выбор финального продукта по набранным баллам."""
    best_product = None
    best_score = -1
    for product in products:
        product_score = credit_products_min_scores.get(product.name)
        if product_score is None:
            continue
        if product_score <= score and product_score > best_score:
            best_product = product
            best_score = product_score
    return best_product


async def pioneer_scoring(
    user_data: UserData,
    credit_products: list[CreditProduct],
) -> ScoringResponse:
    """Выполняет скоринг и возвращает решение (для pioneer-клиента)."""

    if instant_rejection_peoneer(user_data):
        return ScoringResponse(decision=REJECTED, product=None)

    credit_client_score = calculate_pioner_score(user_data)
    product = select_product(
        credit_products,
        credit_client_score,
        PIONEER_CREDIT_PRODUCT_MIN_SCORES,
    )

    if product is None:
        return ScoringResponse(decision=REJECTED, product=None)
    return ScoringResponse(decision=ACCEPTED, product=product)


async def repeater_scoring(
    user_data: UserData,
    credit_history: list[CreditHistory],
    credit_products: list[CreditProduct],
) -> ScoringResponse:
    """Выполняет скоринг и возвращает решение (для repeater-клиента)."""

    if instant_rejection_repeater(user_data, credit_history):
        return ScoringResponse(decision=REJECTED, product=None)

    credit_client_score = calculate_repeater_score(user_data, credit_history)
    product = select_product(
        credit_products,
        credit_client_score,
        REPEATER_CREDIT_PRODUCT_MIN_SCORES,
    )

    if product is None:
        return ScoringResponse(decision=REJECTED, product=None)
    return ScoringResponse(decision=ACCEPTED, product=product)
