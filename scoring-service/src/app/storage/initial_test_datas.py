from datetime import UTC, datetime, timedelta

from app.constants import (
    CLOSED,
    FREELANCE,
    FULL_TIME,
    LOYALTY_LOAN,
    OPEN,
    PRIME_CREDIT,
)
from app.schemas.credit_client import UserData
from app.schemas.credit_history import CreditHistory
from app.storage.in_memory_storage import InMemoryStorage


async def init_test_storage(in_memory_storage: InMemoryStorage) -> None:
    """Заполняет InMemoryStorage тестовыми данными."""
    today = datetime.now(tz=UTC).date()
    profiles: list[tuple[UserData, list[CreditHistory]]] = [
        # 1. Высокий балл
        (
            UserData(
                phone="79111111111",
                age=30,
                monthly_income=80_000,
                employment_type=FULL_TIME,
                has_property=True,
            ),
            [
                CreditHistory(
                    product_name=PRIME_CREDIT,
                    amount=150_000,
                    issue_date=today - timedelta(days=730),
                    term_days=90,
                    status=CLOSED,
                    close_date=today - timedelta(days=640),
                ),
                CreditHistory(
                    product_name=PRIME_CREDIT,
                    amount=150_000,
                    issue_date=today - timedelta(days=200),
                    term_days=90,
                    status=CLOSED,
                    close_date=today - timedelta(days=110),
                ),
            ],
        ),
        # 2. 8 баллов
        (
            UserData(
                phone="79111111112",
                age=25,
                monthly_income=15_000,
                employment_type=FULL_TIME,
                has_property=True,
            ),
            [
                CreditHistory(
                    product_name=PRIME_CREDIT,
                    amount=40_000,
                    issue_date=today - timedelta(days=200),
                    term_days=90,
                    status=CLOSED,
                    close_date=today - timedelta(days=110),
                ),
            ],
        ),
        # 3. 7 баллов
        (
            UserData(
                phone="79111111113",
                age=30,
                monthly_income=35_000,
                employment_type=FREELANCE,
                has_property=False,
            ),
            [
                CreditHistory(
                    product_name=LOYALTY_LOAN,
                    amount=40_000,
                    issue_date=today - timedelta(days=30),
                    term_days=30,
                    status=CLOSED,
                    close_date=today - timedelta(days=1),
                ),
            ],
        ),
        # 4. Отказ: возраст < 18
        (
            UserData(
                phone="79111111114",
                age=17,
                monthly_income=50_000,
                employment_type=FULL_TIME,
                has_property=False,
            ),
            [],
        ),
        # 5. Отказ: открытый кредит, правило 180 дней
        (
            UserData(
                phone="79111111115",
                age=35,
                monthly_income=60_000,
                employment_type=FULL_TIME,
                has_property=True,
            ),
            [
                CreditHistory(
                    product_name=PRIME_CREDIT,
                    amount=150_000,
                    issue_date=today - timedelta(days=200),
                    term_days=250,
                    status=OPEN,
                    close_date=None,
                ),
            ],
        ),
        # 6. Отказ: низкий балл (5)
        (
            UserData(
                phone="79111111116",
                age=20,
                monthly_income=15_000,
                employment_type=FREELANCE,
                has_property=False,
            ),
            [
                CreditHistory(
                    product_name=LOYALTY_LOAN,
                    amount=50_000,
                    issue_date=today - timedelta(days=100),
                    term_days=30,
                    status=CLOSED,
                    close_date=today - timedelta(days=70),
                ),
            ],
        ),
        # 7. Отказ: просрочка в истории
        (
            UserData(
                phone="79111111117",
                age=30,
                monthly_income=50_000,
                employment_type=FREELANCE,
                has_property=False,
            ),
            [
                CreditHistory(
                    product_name=LOYALTY_LOAN,
                    amount=50_000,
                    issue_date=today - timedelta(days=240),
                    term_days=30,
                    status=CLOSED,
                    close_date=today - timedelta(days=20),
                ),
            ],
        ),
        # 8. Высокий балл
        (
            UserData(
                phone="79211111111",
                age=30,
                monthly_income=80_000,
                employment_type=FULL_TIME,
                has_property=True,
            ),
            [
                CreditHistory(
                    product_name=PRIME_CREDIT,
                    amount=150_000,
                    issue_date=today - timedelta(days=730),
                    term_days=90,
                    status=CLOSED,
                    close_date=today - timedelta(days=640),
                ),
            ],
        ),
        # 9. 7 баллов
        (
            UserData(
                phone="79311111111",
                age=30,
                monthly_income=35_000,
                employment_type=FREELANCE,
                has_property=False,
            ),
            [
                CreditHistory(
                    product_name=LOYALTY_LOAN,
                    amount=40_000,
                    issue_date=today - timedelta(days=30),
                    term_days=30,
                    status=CLOSED,
                    close_date=today - timedelta(days=1),
                ),
            ],
        ),
        # 10. Высокий балл
        (
            UserData(
                phone="79411111111",
                age=30,
                monthly_income=80_000,
                employment_type=FULL_TIME,
                has_property=True,
            ),
            [
                CreditHistory(
                    product_name=PRIME_CREDIT,
                    amount=150_000,
                    issue_date=today - timedelta(days=730),
                    term_days=90,
                    status=CLOSED,
                    close_date=today - timedelta(days=640),
                ),
            ],
        ),
        # 11. Высокий балл
        (
            UserData(
                phone="79511111111",
                age=30,
                monthly_income=80_000,
                employment_type=FULL_TIME,
                has_property=True,
            ),
            [
                CreditHistory(
                    product_name=PRIME_CREDIT,
                    amount=150_000,
                    issue_date=today - timedelta(days=730),
                    term_days=90,
                    status=CLOSED,
                    close_date=today - timedelta(days=640),
                ),
            ],
        ),
        # 12. Высокий балл, пустая история
        (
            UserData(
                phone="79121111111",
                age=30,
                monthly_income=80_000,
                employment_type=FULL_TIME,
                has_property=True,
            ),
            [],
        ),
        # 13.  Отказ: просрочка в истории (открытый кредит)
        (
            UserData(
                phone="79211111121",
                age=30,
                monthly_income=80_000,
                employment_type=FULL_TIME,
                has_property=True,
            ),
            [
                CreditHistory(
                    product_name=PRIME_CREDIT,
                    amount=150_000,
                    issue_date=today - timedelta(days=100),
                    term_days=90,
                    status=OPEN,
                    close_date=None,
                ),
            ],
        ),
        # 14. Второй открытый кредит
        (
            UserData(
                phone="79111111131",
                age=35,
                monthly_income=60_000,
                employment_type=FULL_TIME,
                has_property=True,
            ),
            [
                CreditHistory(
                    product_name=PRIME_CREDIT,
                    amount=150_000,
                    issue_date=today - timedelta(days=60),
                    term_days=90,
                    status=OPEN,
                    close_date=None,
                ),
            ],
        ),
    ]

    for user_data, credit_history in profiles:
        await in_memory_storage.save_or_update_client(user_data)
        for credit_history_record in credit_history:
            await in_memory_storage.add_history(
                user_data.phone, credit_history_record
            )
