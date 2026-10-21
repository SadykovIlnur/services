from decimal import Decimal
from typing import Final, Literal


# Тип клиента
type FlowType = Literal["pioneer", "repeater"]

# Тип клиента (нового)
PIONEER: Final[FlowType] = "pioneer"

# Тип клиента (повторного)
REPEATER: Final[FlowType] = "repeater"

# Паттерн телефонного номера
PHONE_PATTERN = r"^7\d{10}$"


from app.schemas.product import CreditProduct  # noqa: E402


# Список кредитных продуктов (для pioneer-клиента)
PIONEER_CREDIT_PRODUCTS = [
    CreditProduct(
        name="MicroLoan",
        max_amount=3_000_000,
        term_days=30,
        interest_rate_daily=Decimal("2.0"),
    ),
    CreditProduct(
        name="QuickMoney",
        max_amount=1_500_000,
        term_days=15,
        interest_rate_daily=Decimal("2.5"),
    ),
    CreditProduct(
        name="ConsumerLoan",
        max_amount=50_000_000,
        term_days=90,
        interest_rate_daily=Decimal("1.5"),
    ),
]

# Список кредитных продуктов (для repeater-клиента)
REPEATER_CREDIT_PRODUCTS = [
    CreditProduct(
        name="LoyaltyLoan",
        max_amount=50_000,
        term_days=60,
        interest_rate_daily=Decimal("1.8"),
    ),
    CreditProduct(
        name="AdvantagePlus",
        max_amount=120_000,
        term_days=90,
        interest_rate_daily=Decimal("1.6"),
    ),
    CreditProduct(
        name="PrimeCredit",
        max_amount=240_000,
        term_days=120,
        interest_rate_daily=Decimal("1.4"),
    ),
]
