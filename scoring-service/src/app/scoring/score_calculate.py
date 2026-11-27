from app.constants import (
    ACCEPTED,
    PIONEER_CREDIT_PRODUCT_MIN_SCORES,
    REJECTED,
    REPEATER_CREDIT_PRODUCT_MIN_SCORES,
)
from app.schemas.credit_client import UserData
from app.schemas.credit_history import CreditHistory
from app.schemas.product import CreditProduct
from app.schemas.scoring import ScoringResponse
from app.scoring.scoring_rules import (
    calculate_pioneer_score,
    calculate_repeater_score,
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


def _scoring_base(
    score: int,
    credit_products: list[CreditProduct],
    credit_products_min_scores: dict[str, int],
) -> ScoringResponse:
    """Общая логика скорингов."""
    product = select_product(
        credit_products, score, credit_products_min_scores
    )
    if product is None:
        return ScoringResponse(decision=REJECTED, product=None)
    return ScoringResponse(decision=ACCEPTED, product=product)


async def pioneer_scoring(
    user_data: UserData,
    credit_products: list[CreditProduct],
) -> ScoringResponse:
    """Выполняет скоринг и возвращает решение (для pioneer-клиента)."""

    return _scoring_base(
        calculate_pioneer_score(user_data),
        credit_products,
        PIONEER_CREDIT_PRODUCT_MIN_SCORES,
    )


async def repeater_scoring(
    user_data: UserData,
    credit_history: list[CreditHistory],
    credit_products: list[CreditProduct],
) -> ScoringResponse:
    """Выполняет скоринг и возвращает решение (для repeater-клиента)."""

    return _scoring_base(
        calculate_repeater_score(user_data, credit_history),
        credit_products,
        REPEATER_CREDIT_PRODUCT_MIN_SCORES,
    )
