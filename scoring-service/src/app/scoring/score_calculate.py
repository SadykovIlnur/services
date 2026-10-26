from datetime import UTC, date, datetime, timedelta

from app.constants import (
    ACCEPTED,
    MAX_OPEN_CREDIT_DAYS,
    MIN_AGE,
    MIN_MONTHLY_INCOME,
    OPEN,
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
    calculate_pioneer_score,
    calculate_repeater_score,
)


def instant_rejection_pioneer(user_data: UserData) -> bool:
    """Немедленный отказ в скоринге (pioneer)."""
    return (
        user_data.age < MIN_AGE
        or user_data.monthly_income < MIN_MONTHLY_INCOME
        or user_data.employment_type == UNEMPLOYED
    )


def is_overdue(record: CreditHistory, today: date) -> bool:
    """Проверка наличия просрочки в кредите."""
    deadline = record.issue_date + timedelta(days=record.term_days)
    if record.status == OPEN:
        return today > deadline
    if record.close_date is None:
        return False
    return record.close_date > deadline


def is_long_open_credit(record: CreditHistory, today: date) -> bool:
    """Проверка наличия открытого кредита с датой выдачи более 180 дней."""
    return record.status == OPEN and today > (
        record.issue_date + timedelta(days=MAX_OPEN_CREDIT_DAYS)
    )


def instant_rejection_repeater(
    user_data: UserData,
    credit_history: list[CreditHistory],
) -> bool:
    """Немедленный отказ в скоринге (repeater)."""
    today = datetime.now(tz=UTC).date()
    if user_data.age < MIN_AGE:
        return True
    return any(
        is_overdue(record, today) or is_long_open_credit(record, today)
        for record in credit_history
    )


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

    if instant_rejection_pioneer(user_data):
        return ScoringResponse(decision=REJECTED, product=None)

    credit_client_score = calculate_pioneer_score(user_data)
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
