from datetime import UTC, datetime, timedelta

import pytest

from app.constants import (
    ACCEPTED,
    ADVANTAGE_PLUS,
    CONSUMER_LOAN,
    CLOSED,
    FREELANCE,
    FULL_TIME,
    LOYALTY_LOAN,
    PRIME_CREDIT,
    QUICK_MONEY,
    MICRO_LOAN,
    OPEN,
    PIONEER_CREDIT_PRODUCT_MIN_SCORES,
    REJECTED,
    UNEMPLOYED
)
from app.scoring.score_calculate import (
    instant_rejection_peoneer,
    instant_rejection_repeater,
    pioneer_scoring,
    repeater_scoring,
    select_product,
)


class TestInstantRejectionPeoneer:
    """Тесты немедленного отказа в скоринге (peoneer)."""

    @pytest.mark.parametrize(
        "age",
        [
            pytest.param(0, id="zero_age"),
            pytest.param(10, id="child"),
            pytest.param(17, id="one_year_below_min"),
        ],
    )
    def test_underage_is_rejected(self, user_data_factory, age: int) -> None:
        """Возраст менее 18 лет."""
        assert instant_rejection_peoneer(user_data_factory(age=age))

    @pytest.mark.parametrize(
        "income",
        [
            pytest.param(0, id="zero_income"),
            pytest.param(1, id="min_income"),
            pytest.param(9_999, id="one_below_min"),
        ],
    )
    def test_low_income_is_rejected(
        self, user_data_factory, income: int
    ) -> None:
        """Ежемесячный доход менее 10000."""
        assert instant_rejection_peoneer(
            user_data_factory(monthly_income=income)
        )

    def test_unemployed_is_rejected(self, user_data_factory) -> None:
        """Статус занятости: безработный."""
        user = user_data_factory(employment_type=UNEMPLOYED)
        assert instant_rejection_peoneer(user)

    def test_valid_data_is_not_rejected(self, user_data_factory) -> None:
        """Валидные минимальные требования не отклоняется."""
        user = user_data_factory(age=18, monthly_income=10_000)
        assert not instant_rejection_peoneer(user)

    def test_boundary_age_is_not_rejected(self, user_data_factory) -> None:
        """Проверка пограничных значений (возраст 18 лет)."""
        assert not instant_rejection_peoneer(user_data_factory(age=18))

    def test_boundary_monthly_income_is_not_rejected(
            self, user_data_factory
    ) -> None:
        """Проверка пограничных значений (доход 10_000)."""
        assert not instant_rejection_peoneer(
            user_data_factory(monthly_income=10_000)
        )


class TestInstantRejectionRepeater:
    """Тесты немедленного отказа в скоринге (repeater)."""

    def test_empty_history_is_not_rejected(self, user_data_factory) -> None:
        """Пустая история не отклоняется."""
        assert not instant_rejection_repeater(user_data_factory(), [])

    @pytest.mark.parametrize("age", [0, 10, 17])
    def test_underage_repeater_is_rejected(
        self, user_data_factory, credit_history_factory, age: int
    ) -> None:
        """Возраст менее 18 лет."""
        assert instant_rejection_repeater(user_data_factory(age=age), [])

    def test_boundary_repeater_age_is_not_rejected(
        self, user_data_factory, credit_history_factory
    ) -> None:
        """Проверка пограничных значений (возраст 18 лет)."""
        assert not instant_rejection_repeater(user_data_factory(age=18), [])

    def test_open_credit_is_rejected(
        self, user_data_factory, credit_history_factory
    ) -> None:
        """Наличие открытого кредита."""
        record = credit_history_factory(status=OPEN, close_date=None)
        assert instant_rejection_repeater(user_data_factory(), [record])

    def test_none_close_date_is_rejected(
        self, user_data_factory, credit_history_factory
    ) -> None:
        """Запись без close_date/None - отказ."""
        record = credit_history_factory(status=CLOSED, close_date=None)
        assert instant_rejection_repeater(user_data_factory(), [record])

    @pytest.mark.parametrize(
        ("overdue_days", "expected_rejection"),
        [
            (190, True),
            (180, False),
        ],
    )
    def test_overdue_rejection(
        self,
        user_data_factory,
        credit_history_factory,
        overdue_days,
        expected_rejection,
    ) -> None:
        """Просрочка более 180 дней - отказ."""
        today = datetime.now(tz=UTC).date()
        term_days = 30
        time_delta = overdue_days + term_days
        record = credit_history_factory(
            issue_date=today - timedelta(days=time_delta),
            term_days=term_days,
            close_date=today,
            status=CLOSED,
        )
        assert instant_rejection_repeater(
            user_data_factory(),
            [record]
        ) is expected_rejection

    def test_valid_history_is_not_rejected(
        self, user_data_factory, credit_history_factory
    ) -> None:
        """Валидные минимальные требования не отклоняется."""
        assert not instant_rejection_repeater(
            user_data_factory(), [credit_history_factory()]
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
    async def test_rejected_when_underage(
        self, user_data_factory, credit_product_factory
    ) -> None:
        """Немедленный отказ при возрасте менее 18 лет."""
        response = await pioneer_scoring(
            user_data=user_data_factory(age=17),
            credit_products=[credit_product_factory()]
        )
        assert response.decision == REJECTED
        assert response.product is None

    @pytest.mark.asyncio
    async def test_rejected_when_low_income(
        self, user_data_factory, credit_product_factory
    ) -> None:
        """Немедленный отказ при доходе менее 10000."""
        response = await pioneer_scoring(
            user_data=user_data_factory(monthly_income=5_000),
            credit_products=[credit_product_factory()])
        assert response.decision == REJECTED
        assert response.product is None

    @pytest.mark.asyncio
    async def test_rejected_when_unemployed_status(
        self, user_data_factory, credit_product_factory
    ) -> None:
        """Немедленный отказ при статусе занятости: безработный."""
        response = await pioneer_scoring(
            user_data=user_data_factory(employment_type=UNEMPLOYED),
            credit_products=[credit_product_factory()]
        )
        assert response.decision == REJECTED
        assert response.product is None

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
        credit_history = [
            credit_history_factory(
                amount=150_000,
            )
        ]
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
    async def test_rejected_when_repeater_underage(
        self,
        user_data_factory,
        credit_product_factory,
        credit_history_factory,
    ) -> None:
        """Немедленный отказ при возрасте менее 18 лет."""
        response = await repeater_scoring(
            user_data=user_data_factory(age=17),
            credit_history=[credit_history_factory()],
            credit_products=[credit_product_factory()]
        )
        assert response.decision == REJECTED
        assert response.product is None

    @pytest.mark.asyncio
    async def test_rejected_when_open_credit(
        self,
        user_data_factory,
        credit_product_factory,
        credit_history_factory,
    ) -> None:
        """Немедленный отказ при наличии открытого кредита."""
        credit_history = [
            credit_history_factory(status=OPEN, close_date=None),
        ]
        response = await repeater_scoring(
            user_data=user_data_factory(),
            credit_history=credit_history,
            credit_products=[credit_product_factory(name=LOYALTY_LOAN)],
        )
        assert response.decision == REJECTED
        assert response.product is None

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
