from datetime import UTC, datetime, timedelta

from app.constants import CLOSED, FREELANCE, FULL_TIME, OPEN, PRIME_CREDIT
from app.schemas.loan_history import LoanHistory
from app.schemas.profile import Profile
from app.storage.in_memory_storage import InMemoryStorage


async def init_test_storage(in_memory_storage: InMemoryStorage) -> None:
    """Заполняет InMemoryStorage тестовыми данными."""
    today = datetime.now(tz=UTC).date()
    profiles: list[tuple[str, Profile, list[LoanHistory]]] = [
        # 1. Высокий балл
        (
            "79111111111",
            Profile(
                age=30,
                monthly_income=80_000,
                employment_type=FULL_TIME,
                has_property=True,
            ),
            [
                LoanHistory(
                    loan_id="loan_79111111111_20230115120000",
                    product_name=PRIME_CREDIT,
                    amount=150_000,
                    issue_date=today - timedelta(days=730),
                    term_days=90,
                    status=CLOSED,
                    close_date=today - timedelta(days=640),
                ),
                LoanHistory(
                    loan_id="loan_79111111111_20240115120000",
                    product_name=PRIME_CREDIT,
                    amount=150_000,
                    issue_date=today - timedelta(days=200),
                    term_days=90,
                    status=CLOSED,
                    close_date=today - timedelta(days=110),
                ),
            ],
        ),
        # 2. Высокий балл
        (
            "79111111112",
            Profile(
                age=30,
                monthly_income=80_000,
                employment_type=FULL_TIME,
                has_property=True,
            ),
            [
                LoanHistory(
                    loan_id="loan_79111111112_20230115120000",
                    product_name=PRIME_CREDIT,
                    amount=150_000,
                    issue_date=today - timedelta(days=730),
                    term_days=90,
                    status=CLOSED,
                    close_date=today - timedelta(days=640),
                ),
            ],
        ),
        # 3. Высокий балл
        (
            "79111111113",
            Profile(
                age=30,
                monthly_income=80_000,
                employment_type=FULL_TIME,
                has_property=True,
            ),
            [
                LoanHistory(
                    loan_id="loan_79111111113_20230115120000",
                    product_name=PRIME_CREDIT,
                    amount=150_000,
                    issue_date=today - timedelta(days=730),
                    term_days=90,
                    status=CLOSED,
                    close_date=today - timedelta(days=640),
                ),
            ],
        ),
        # 4. Отказ: открытый кредит
        (
            "79111111114",
            Profile(
                age=35,
                monthly_income=60_000,
                employment_type=FULL_TIME,
                has_property=True,
            ),
            [
                LoanHistory(
                    loan_id="loan_79111111114_20240116120000",
                    product_name=PRIME_CREDIT,
                    amount=150_000,
                    issue_date=today - timedelta(days=200),
                    term_days=250,
                    status=OPEN,
                    close_date=None,
                ),
            ],
        ),
        # 5. Отказ: открытый кредит
        (
            "79111111115",
            Profile(
                age=35,
                monthly_income=60_000,
                employment_type=FULL_TIME,
                has_property=True,
            ),
            [
                LoanHistory(
                    loan_id="loan_79111111115_20240116120000",
                    product_name=PRIME_CREDIT,
                    amount=150_000,
                    issue_date=today - timedelta(days=200),
                    term_days=250,
                    status=OPEN,
                    close_date=None,
                ),
            ],
        ),
        # 6. Высокий балл, пустая история
        (
            "79111111116",
            Profile(
                age=30,
                monthly_income=80_000,
                employment_type=FULL_TIME,
                has_property=True,
            ),
            [],
        ),
        # 7. 8 баллов
        (
            "79111111118",
            Profile(
                age=25,
                monthly_income=15_000,
                employment_type=FULL_TIME,
                has_property=True,
            ),
            [
                LoanHistory(
                    loan_id="loan_79111111118_20240116120000",
                    product_name=PRIME_CREDIT,
                    amount=40_000,
                    issue_date=today - timedelta(days=200),
                    term_days=90,
                    status=CLOSED,
                    close_date=today - timedelta(days=110),
                ),
            ],
        ),
        # 8. 7 баллов
        (
            "79111111119",
            Profile(
                age=30,
                monthly_income=35_000,
                employment_type=FREELANCE,
                has_property=False,
            ),
            [
                LoanHistory(
                    loan_id="loan_79111111119_20240116120000",
                    product_name=PRIME_CREDIT,
                    amount=40_000,
                    issue_date=today - timedelta(days=30),
                    term_days=30,
                    status=CLOSED,
                    close_date=today - timedelta(days=1),
                ),
            ],
        ),
        # 9. Отказ: возраст < 18
        (
            "79111111914",
            Profile(
                age=17,
                monthly_income=50_000,
                employment_type=FULL_TIME,
                has_property=False,
            ),
            [],
        ),
        # 10. Отказ: открытый кредит, правило 180 дней
        (
            "79111111915",
            Profile(
                age=35,
                monthly_income=60_000,
                employment_type=FULL_TIME,
                has_property=True,
            ),
            [
                LoanHistory(
                    loan_id="loan_79111111915_20240116120000",
                    product_name=PRIME_CREDIT,
                    amount=150_000,
                    issue_date=today - timedelta(days=200),
                    term_days=250,
                    status=OPEN,
                    close_date=None,
                ),
            ],
        ),
        # 11. Отказ: низкий балл (5)
        (
            "79111111916",
            Profile(
                age=20,
                monthly_income=15_000,
                employment_type=FREELANCE,
                has_property=False,
            ),
            [
                LoanHistory(
                    loan_id="loan_79111111119_20240116120000",
                    product_name=PRIME_CREDIT,
                    amount=50_000,
                    issue_date=today - timedelta(days=100),
                    term_days=30,
                    status=CLOSED,
                    close_date=today - timedelta(days=70),
                ),
            ],
        ),
        # 12. Отказ: просрочка в истории
        (
            "79111111917",
            Profile(
                age=30,
                monthly_income=50_000,
                employment_type=FREELANCE,
                has_property=False,
            ),
            [
                LoanHistory(
                    loan_id="loan_79111111119_20240116120000",
                    product_name=PRIME_CREDIT,
                    amount=50_000,
                    issue_date=today - timedelta(days=240),
                    term_days=30,
                    status=CLOSED,
                    close_date=today - timedelta(days=20),
                ),
            ],
        ),
        # 13. Высокий балл
        (
            "79211111911",
            Profile(
                age=30,
                monthly_income=80_000,
                employment_type=FULL_TIME,
                has_property=True,
            ),
            [
                LoanHistory(
                    loan_id="loan_79111111119_20240116120000",
                    product_name=PRIME_CREDIT,
                    amount=150_000,
                    issue_date=today - timedelta(days=730),
                    term_days=90,
                    status=CLOSED,
                    close_date=today - timedelta(days=640),
                ),
            ],
        ),
        # 14. 7 баллов
        (
            "79311111911",
            Profile(
                age=30,
                monthly_income=35_000,
                employment_type=FREELANCE,
                has_property=False,
            ),
            [
                LoanHistory(
                    loan_id="loan_79111111119_20240116120000",
                    product_name=PRIME_CREDIT,
                    amount=40_000,
                    issue_date=today - timedelta(days=30),
                    term_days=30,
                    status=CLOSED,
                    close_date=today - timedelta(days=1),
                ),
            ],
        ),
        # 15. Высокий балл
        (
            "79411111911",
            Profile(
                age=30,
                monthly_income=80_000,
                employment_type=FULL_TIME,
                has_property=True,
            ),
            [
                LoanHistory(
                    loan_id="loan_79111111119_20240116120000",
                    product_name=PRIME_CREDIT,
                    amount=150_000,
                    issue_date=today - timedelta(days=730),
                    term_days=90,
                    status=CLOSED,
                    close_date=today - timedelta(days=640),
                ),
            ],
        ),
        # 16. Высокий балл
        (
            "79511111911",
            Profile(
                age=30,
                monthly_income=80_000,
                employment_type=FULL_TIME,
                has_property=True,
            ),
            [
                LoanHistory(
                    loan_id="loan_79111111119_20240116120000",
                    product_name=PRIME_CREDIT,
                    amount=150_000,
                    issue_date=today - timedelta(days=730),
                    term_days=90,
                    status=CLOSED,
                    close_date=today - timedelta(days=640),
                ),
            ],
        ),
        # 17. Высокий балл, пустая история
        (
            "79121111911",
            Profile(
                age=30,
                monthly_income=80_000,
                employment_type=FULL_TIME,
                has_property=True,
            ),
            [],
        ),
        # 18. Высокий балл
        (
            "79111111931",
            Profile(
                age=35,
                monthly_income=60_000,
                employment_type=FULL_TIME,
                has_property=True,
            ),
            [
                LoanHistory(
                    loan_id="loan_79111111119_20240116120000",
                    product_name=PRIME_CREDIT,
                    amount=150_000,
                    issue_date=today - timedelta(days=60),
                    term_days=90,
                    status=OPEN,
                    close_date=None,
                ),
            ],
        ),
        # 19. Отказ: просрочка в истории (в открытом кредите)
        (
            "79111119121",
            Profile(
                age=30,
                monthly_income=80_000,
                employment_type=FULL_TIME,
                has_property=True,
            ),
            [
                LoanHistory(
                    loan_id="loan_79111111121_20240116120000",
                    product_name=PRIME_CREDIT,
                    amount=150_000,
                    issue_date=today - timedelta(days=100),
                    term_days=90,
                    status=OPEN,
                    close_date=None,
                ),
            ],
        ),
    ]

    await in_memory_storage.save_profiles(profiles)
