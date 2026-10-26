from datetime import UTC, datetime, timedelta

from app.constants import CLOSED, FULL_TIME, OPEN, PRIME_CREDIT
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
                    loan_id="loan_20250101_001",
                    product_name=PRIME_CREDIT,
                    amount=150_000,
                    issue_date=today - timedelta(days=730),
                    term_days=90,
                    status=CLOSED,
                    close_date=today - timedelta(days=640),
                ),
                LoanHistory(
                    loan_id="loan_20250101_002",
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
                    loan_id="loan_20250101_001",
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
                    loan_id="loan_20250101_001",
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
                    loan_id="loan_20250102_001",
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
                    loan_id="loan_20250102_001",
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
    ]

    await in_memory_storage.save_profiles(profiles)
