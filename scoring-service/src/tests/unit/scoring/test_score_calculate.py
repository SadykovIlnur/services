import pytest

from app.constants import ACCEPTED, FREELANCE, FULL_TIME, REJECTED, UNEMPLOYED
from app.scoring.score_calculate import (
    calculate_age_score,
    calculate_employment_type_score,
    calculate_has_property_score,
    calculate_monthly_income_score,
    calculate_score,
    instant_rejection,
    scoring,
    select_product,
)
from app.schemas.scoring import ScoringRequest


class TestInstantRejection:
    """Тесты немедленного отказа в скоринге."""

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
        assert instant_rejection(user_data_factory(age=age)) is True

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
        assert instant_rejection(
            user_data_factory(monthly_income=income)
        ) is True

    def test_unemployed_is_rejected(self, user_data_factory) -> None:
        """Статус занятости: безработный."""
        user = user_data_factory(employment_type=UNEMPLOYED)
        assert instant_rejection(user) is True

    def test_valid_data_is_not_rejected(self, user_data_factory) -> None:
        """Валидные минимальные требования не отклоняется."""
        user = user_data_factory(age=18, monthly_income=10_000)
        assert instant_rejection(user) is False

    def test_boundary_age_is_not_rejected(self, user_data_factory) -> None:
        """Проверка пограничных значений (возраст 18 лет)."""
        assert instant_rejection(user_data_factory(age=18)) is False

    def test_boundary_monthly_income_is_not_rejected(
            self, user_data_factory
    ) -> None:
        """Проверка пограничных значений (доход 10_000)."""
        assert instant_rejection(
            user_data_factory(monthly_income=10_000)
        ) is False


@pytest.mark.parametrize(
    ("age", "score"),
    [
        pytest.param(0, 0, id="zero_age"),
        pytest.param(1, 0, id="below_min_age"),
        pytest.param(17, 0, id="one_year_below_min"),
        pytest.param(18, 1, id="age_lower_boundary"),
        pytest.param(19, 1, id="lower_range_inside"),
        pytest.param(25, 1, id="lower_range_upper_boundary"),
        pytest.param(26, 3, id="middle_range_lower_boundary"),
        pytest.param(39, 3, id="middle_range_inside"),
        pytest.param(40, 3, id="middle_range_upper_boundary"),
        pytest.param(41, 2, id="older_range_lower_boundary"),
        pytest.param(119, 2, id="older_range_inside"),
        pytest.param(120, 2, id="older_range_upper_boundary"),
    ],
)
def test_calculate_age_score(age: int, score: int) -> None:
    """Корректное начисление баллов за возраст."""
    assert calculate_age_score(age) == score


@pytest.mark.parametrize(
    ("monthly_income", "score"),
    [
        pytest.param(0, 0, id="zero_income"),
        pytest.param(9_999, 0, id="one_below_min"),
        pytest.param(10_000, 1, id="low_range_lower_boundary"),
        pytest.param(15_000, 1, id="low_range_inside"),
        pytest.param(29_999, 1, id="low_range_upper_boundary"),
        pytest.param(30_000, 2, id="middle_range_lower_boundary"),
        pytest.param(35_000, 2, id="middle_range_inside"),
        pytest.param(49_999, 2, id="middle_range_upper_boundary"),
        pytest.param(50_000, 3, id="high_range_lower_boundary"),
        pytest.param(1_000_000, 3, id="high_range_inside"),
    ],
)
def test_calculate_monthly_income_score(
    monthly_income: int, score: int
) -> None:
    """Корректное начисление баллов за доход."""
    assert calculate_monthly_income_score(monthly_income) == score


@pytest.mark.parametrize(
    ("employment_type", "score"),
    [
        (FREELANCE, 1),
        (FULL_TIME, 3),
        (UNEMPLOYED, 0),
    ],
)
def test_calculate_employment_type_score(
    employment_type: str, score: int
) -> None:
    """Корректное начисление баллов за тип занятости."""
    assert calculate_employment_type_score(employment_type) == score


@pytest.mark.parametrize(
    ("has_property", "score"),
    [
        pytest.param(True, 2, id="has_property"),
        pytest.param(False, 0, id="has_no_property"),
    ],
)
def test_calculate_has_property_score(
    has_property: bool, score: int
) -> None:
    """Корректное начисление баллов за наличие недвижимости."""
    assert calculate_has_property_score(has_property) == score


class TestCalculateScore:
    """Проверяют корректный подсчет итоговых баллов."""

    def test_max_score(self, user_data_factory) -> None:
        """Максимально возможная сумма баллов (11)."""
        user_data = user_data_factory(
            age=28,
            monthly_income=50_000,
            employment_type=FULL_TIME,
            has_property=True,
        )
        assert calculate_score(user_data) == 3 + 3 + 3 + 2

    def test_minimal_score(self, user_data_factory) -> None:
        """Минимально возможная сумма баллов (3)."""
        user_data = user_data_factory(
            age=18,
            monthly_income=10_000,
            employment_type=FREELANCE,
            has_property=False,
        )
        assert calculate_score(user_data) == 1 + 1 + 1 + 0

    def test_middle_score(self, user_data_factory) -> None:
        """Средняя сумма баллов (7)."""
        user_data = user_data_factory(
            age=25,
            monthly_income=10_000,
            employment_type=FULL_TIME,
            has_property=True,
        )
        assert calculate_score(user_data) == 1 + 1 + 3 + 2


class TestSelectProduct:
    """Проверяют корректный выбор продукта по итоговым баллам."""

    def test_empty_products_returns_none(self) -> None:
        """Пустой список продуктов возвращает None."""
        assert select_product([], score=10) is None

    def test_unknown_products_are_skipped(
            self, credit_product_factory
    ) -> None:
        """Неизвестные продукты игнорируются (возвращает None)."""
        products = [
            credit_product_factory(name="ConsumerLaon"),
            credit_product_factory(name="qwerty"),
        ]
        assert select_product(products, score=10) is None

    def test_score_below_minimum_returns_none(
        self, credit_product_factory
    ) -> None:
        """Менее 4 баллов возвращает None."""
        products = [credit_product_factory()]
        assert select_product(products, score=4) is None

    def test_higher_score_product(self, credit_product_factory) -> None:
        """Максимальное кол-во баллов. Выбирается лучший продукт."""
        products = [
            credit_product_factory(name="MicroLoan"),
            credit_product_factory(name="QuickMoney"),
            credit_product_factory(name="ConsumerLoan"),
        ]
        result = select_product(products, score=10)
        assert result is not None
        assert result.name == "ConsumerLoan"

    def test_lower_score_product(self, credit_product_factory) -> None:
        """6 баллов. Выбирается худший продукт."""
        products = [
            credit_product_factory(name="MicroLoan"),
            credit_product_factory(name="QuickMoney"),
            credit_product_factory(name="ConsumerLoan"),
        ]
        result = select_product(products, score=6)
        assert result is not None
        assert result.name == "MicroLoan"

    def test_average_score_product(self, credit_product_factory) -> None:
        """7 баллов. Выбирается средний продукт."""
        products = [
            credit_product_factory(name="MicroLoan"),
            credit_product_factory(name="QuickMoney"),
            credit_product_factory(name="ConsumerLoan"),
        ]
        result = select_product(products, score=7)
        assert result is not None
        assert result.name == "QuickMoney"

    def test_products_order_in_list_doesnt_mean(
        self, credit_product_factory
    ) -> None:
        """Порядок продуктов в списке не влияет на выбор."""
        products = [
            credit_product_factory(name="ConsumerLoan"),
            credit_product_factory(name="MicroLoan"),
            credit_product_factory(name="QuickMoney"),
        ]
        result = select_product(products, score=7)
        assert result is not None
        assert result.name == "QuickMoney"

    def test_only_products_in_request_considered(
        self, credit_product_factory
    ) -> None:
        """Учитываются только продукты, переданные в запросе."""
        products = [credit_product_factory(name="MicroLoan")]
        result = select_product(products, score=10)
        assert result is not None
        assert result.name == "MicroLoan"


class TestScoringFunction:
    """Проверяет выполнение скоринга и возвращаемое решение."""

    @pytest.mark.asyncio
    async def test_accepted_with_best_score(
        self, user_data_factory, credit_product_factory
    ) -> None:
        """Максимальное кол-во баллов. Выбирается лучший продукт."""
        request = ScoringRequest(
            user_data=user_data_factory(),
            products=[
                credit_product_factory(name="MicroLoan"),
                credit_product_factory(name="QuickMoney"),
                credit_product_factory(name="ConsumerLoan"),
            ],
        )
        response = await scoring(request)
        assert response.decision == ACCEPTED
        assert response.product is not None
        assert response.product.name == "ConsumerLoan"

    @pytest.mark.asyncio
    async def test_rejected_when_underage(
        self, user_data_factory, credit_product_factory
    ) -> None:
        """Немедленный отказ при возрасте менее 18 лет."""
        request = ScoringRequest(
            user_data=user_data_factory(age=17),
            products=[credit_product_factory()],
        )
        response = await scoring(request)
        assert response.decision == REJECTED
        assert response.product is None

    @pytest.mark.asyncio
    async def test_rejected_when_low_income(
        self, user_data_factory, credit_product_factory
    ) -> None:
        """Немедленный отказ при доходе менее 10000."""
        request = ScoringRequest(
            user_data=user_data_factory(monthly_income=5_000),
            products=[credit_product_factory()],
        )
        response = await scoring(request)
        assert response.decision == REJECTED
        assert response.product is None

    @pytest.mark.asyncio
    async def test_rejected_when_unemployed_status(
        self, user_data_factory, credit_product_factory
    ) -> None:
        """Немедленный отказ при статусе занятости: безработный."""
        request = ScoringRequest(
            user_data=user_data_factory(employment_type=UNEMPLOYED),
            products=[credit_product_factory()],
        )
        response = await scoring(request)
        assert response.decision == REJECTED
        assert response.product is None

    @pytest.mark.asyncio
    async def test_rejected_when_no_suitable_product(
        self, user_data_factory, credit_product_factory
    ) -> None:
        """Возвращается отказ, если нет доступных продуктов."""
        request = ScoringRequest(
            user_data=user_data_factory(
                age=18,
                monthly_income=10_000,
                employment_type=FREELANCE,
                has_property=False,
            ),
            products=[credit_product_factory(name="ConsumerLoan")],
        )
        response = await scoring(request)
        assert response.decision == REJECTED
        assert response.product is None

    @pytest.mark.asyncio
    async def test_rejected_when_products_empty(
        self, user_data_factory
    ) -> None:
        """Возвращается отказ при пустом списке кредитных продуктов."""
        request = ScoringRequest(
            user_data=user_data_factory(),
            products=[],
        )
        response = await scoring(request)
        assert response.decision == REJECTED
        assert response.product is None

    @pytest.mark.asyncio
    async def test_response_returns_same_request_data(
        self, user_data_factory, credit_product_factory
    ) -> None:
        """Поля продукта в ответе и запросе совпадают."""
        product = credit_product_factory()
        request = ScoringRequest(
            user_data=user_data_factory(),
            products=[product],
        )
        response = await scoring(request)
        assert response.product == product
