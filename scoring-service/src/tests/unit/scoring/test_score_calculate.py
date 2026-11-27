import pytest

from app.constants import (
    ACCEPTED,
    ADVANTAGE_PLUS,
    CONSUMER_LOAN,
    FREELANCE,
    FULL_TIME,
    LOYALTY_LOAN,
    PRIME_CREDIT,
    QUICK_MONEY,
    MICRO_LOAN,
    PIONEER_CREDIT_PRODUCT_MIN_SCORES,
    REJECTED
)
from app.scoring.score_calculate import (
    pioneer_scoring,
    repeater_scoring,
    select_product,
)


class TestSelectProduct:
    """Проверяют корректный выбор продукта по итоговым баллам."""

    def test_empty_products_returns_none(self) -> None:
        """Пустой список продуктов возвращает None."""
        assert select_product(
            [],
            score=10,
            credit_products_min_scores=PIONEER_CREDIT_PRODUCT_MIN_SCORES
        ) is None

    def test_unknown_products_are_skipped(
            self, credit_product_factory
    ) -> None:
        """Неизвестные продукты игнорируются (возвращает None)."""
        products = [
            credit_product_factory(name="ConsumerLaon"),
            credit_product_factory(name="qwerty"),
        ]

        assert select_product(
            products,
            score=10,
            credit_products_min_scores=PIONEER_CREDIT_PRODUCT_MIN_SCORES
        ) is None

    def test_score_below_minimum_returns_none(
        self, credit_product_factory
    ) -> None:
        """Менее 4 баллов возвращает None."""
        products = [credit_product_factory()]

        assert select_product(
            products,
            score=4,
            credit_products_min_scores=PIONEER_CREDIT_PRODUCT_MIN_SCORES
        ) is None

    def test_higher_score_product(self, credit_product_factory) -> None:
        """Максимальное кол-во баллов. Выбирается лучший продукт."""
        products = [
            credit_product_factory(name=MICRO_LOAN),
            credit_product_factory(name=QUICK_MONEY),
            credit_product_factory(name=CONSUMER_LOAN),
        ]

        result = select_product(
            products,
            score=10,
            credit_products_min_scores=PIONEER_CREDIT_PRODUCT_MIN_SCORES
        )

        assert result is not None
        assert result.name == CONSUMER_LOAN

    def test_lower_score_product(self, credit_product_factory) -> None:
        """6 баллов. Выбирается худший продукт."""
        products = [
            credit_product_factory(name=MICRO_LOAN),
            credit_product_factory(name=QUICK_MONEY),
            credit_product_factory(name=CONSUMER_LOAN),
        ]

        result = select_product(
            products,
            score=6,
            credit_products_min_scores=PIONEER_CREDIT_PRODUCT_MIN_SCORES
        )

        assert result is not None
        assert result.name == MICRO_LOAN

    def test_average_score_product(self, credit_product_factory) -> None:
        """7 баллов. Выбирается средний продукт."""
        products = [
            credit_product_factory(name=MICRO_LOAN),
            credit_product_factory(name=QUICK_MONEY),
            credit_product_factory(name=CONSUMER_LOAN),
        ]

        result = select_product(
            products,
            score=7,
            credit_products_min_scores=PIONEER_CREDIT_PRODUCT_MIN_SCORES
        )

        assert result is not None
        assert result.name == QUICK_MONEY

    def test_products_order_in_list_doesnt_mean(
        self, credit_product_factory
    ) -> None:
        """Порядок продуктов в списке не влияет на выбор."""
        products = [
            credit_product_factory(name=CONSUMER_LOAN),
            credit_product_factory(name=MICRO_LOAN),
            credit_product_factory(name=QUICK_MONEY),
        ]

        result = select_product(
            products,
            score=7,
            credit_products_min_scores=PIONEER_CREDIT_PRODUCT_MIN_SCORES
        )

        assert result is not None
        assert result.name == QUICK_MONEY

    def test_only_products_in_request_considered(
        self, credit_product_factory
    ) -> None:
        """Учитываются только продукты, переданные в запросе."""
        products = [credit_product_factory(name=MICRO_LOAN)]

        result = select_product(
            products,
            score=10,
            credit_products_min_scores=PIONEER_CREDIT_PRODUCT_MIN_SCORES
        )

        assert result is not None
        assert result.name == MICRO_LOAN


class TestPioneerScoringFunction:
    """Проверяет выполнение скоринга и возвращаемое решение (для pioneer)."""

    @pytest.mark.asyncio
    async def test_accepted_with_best_score(
        self, user_data_factory, credit_product_factory
    ) -> None:
        """Максимальное кол-во баллов. Выбирается лучший продукт."""
        response = await pioneer_scoring(
            user_data=user_data_factory(),
            credit_products=[
                credit_product_factory(name=MICRO_LOAN),
                credit_product_factory(name=QUICK_MONEY),
                credit_product_factory(name=CONSUMER_LOAN),
            ]
        )

        assert response.decision == ACCEPTED
        assert response.product is not None
        assert response.product.name == CONSUMER_LOAN

    @pytest.mark.asyncio
    async def test_rejected_when_no_suitable_product(
        self, user_data_factory, credit_product_factory
    ) -> None:
        """Возвращается отказ, если нет доступных продуктов."""
        response = await pioneer_scoring(
            user_data=user_data_factory(
                age=18,
                monthly_income=10_000,
                employment_type=FREELANCE,
                has_property=False,
            ),
            credit_products=[credit_product_factory(name=CONSUMER_LOAN)]
        )

        assert response.decision == REJECTED
        assert response.product is None

    @pytest.mark.asyncio
    async def test_rejected_when_products_empty(
        self, user_data_factory
    ) -> None:
        """Возвращается отказ при пустом списке кредитных продуктов."""
        response = await pioneer_scoring(
            user_data=user_data_factory(),
            credit_products=[]
        )

        assert response.decision == REJECTED
        assert response.product is None

    @pytest.mark.asyncio
    async def test_response_returns_same_request_data(
        self, user_data_factory, credit_product_factory
    ) -> None:
        """Поля продукта в ответе и запросе совпадают."""
        product = credit_product_factory()

        response = await pioneer_scoring(
            user_data=user_data_factory(),
            credit_products=[product]
        )

        assert response.product == product


class TestRepeaterScoringFunction:
    """Проверяет выполнение скоринга и возвращаемое решение (для repeater)."""

    @pytest.mark.asyncio
    async def test_accepted_with_best_product(
        self,
        user_data_factory,
        credit_product_factory,
        credit_history_factory,
    ) -> None:
        """Максимальное кол-во баллов. Выбирается лучший продукт."""
        credit_history = [credit_history_factory(amount=150_000)]
        user_data = user_data_factory(
            age=28,
            monthly_income=50_000,
            employment_type=FULL_TIME,
            has_property=True,
        )

        response = await repeater_scoring(
            user_data=user_data,
            credit_history=credit_history,
            credit_products=[
                credit_product_factory(name=LOYALTY_LOAN),
                credit_product_factory(name=ADVANTAGE_PLUS),
                credit_product_factory(name=PRIME_CREDIT),
            ],
        )

        assert response.decision == ACCEPTED
        assert response.product is not None
        assert response.product.name == PRIME_CREDIT

    @pytest.mark.asyncio
    async def test_rejected_when_no_suitable_product_for_repeater(
        self,
        user_data_factory,
        credit_product_factory,
    ) -> None:
        """Возвращается отказ, если нет доступных продуктов."""
        user_data = user_data_factory(
            age=18,
            monthly_income=10_000,
            employment_type=FREELANCE,
            has_property=False,
        )

        response = await repeater_scoring(
            user_data=user_data,
            credit_history=[],
            credit_products=[credit_product_factory(name=PRIME_CREDIT)],
        )

        assert response.decision == REJECTED
        assert response.product is None

    @pytest.mark.asyncio
    async def test_rejected_when_products_empty_for_repeater(
        self, user_data_factory, credit_history_factory
    ) -> None:
        """Возвращается отказ при пустом списке кредитных продуктов."""
        response = await repeater_scoring(
            user_data=user_data_factory(),
            credit_history=[credit_history_factory()],
            credit_products=[],
        )

        assert response.decision == REJECTED
        assert response.product is None

    @pytest.mark.asyncio
    async def test_response_returns_same_request_data_for_repeater(
        self, user_data_factory, credit_product_factory, credit_history_factory
    ) -> None:
        """Поля продукта в ответе и запросе совпадают."""
        product = credit_product_factory(name=LOYALTY_LOAN)

        response = await repeater_scoring(
            user_data=user_data_factory(),
            credit_history=[credit_history_factory()],
            credit_products=[product]
        )

        assert response.product == product
