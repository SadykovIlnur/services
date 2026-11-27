from enum import StrEnum
from typing import Final, Literal


# Тип решения антифродинга
type DecisionType = Literal["passed", "rejected"]

# Тип решения антифродинга (успех)
PASSED: Final[DecisionType] = "passed"

# Тип решения антифродинга (отказ)
REJECTED: Final[DecisionType] = "rejected"

# Тип занятости
type EmploymentType = Literal["unemployed", "freelance", "full_time"]

# Тип занятости (безработный)
UNEMPLOYED: Final[EmploymentType] = "unemployed"

# Тип занятости (фриланс)
FREELANCE: Final[EmploymentType] = "freelance"

# Тип занятости (полная занятость)
FULL_TIME: Final[EmploymentType] = "full_time"

# Статус кредита
type CreditStatus = Literal["open", "closed"]

# Статус кредита (открыт)
OPEN: Final[CreditStatus] = "open"

# Статус кредита (закрыт)
CLOSED: Final[CreditStatus] = "closed"

# Паттерн телефонного номера
PHONE_PATTERN = r"^7\d{10}$"

# Паттерн уникального идентификатора записи займа
# Формат: loan_{phone}_{timestamp}
LOAN_ID_PATTERN = r"^loan_7\d{10}_\d{14}$"

# Минимально-допустимое значение age (возраст)
MIN_AGE = 18

# Минимально-допустимое значение monthly_income (доход)
MIN_MONTHLY_INCOME = 10_000

# Минимально-допустимое значение monthly_income (доход)
# (Дополнительные проверки для PIONEER)
MIN_SUSPICIOUS_INCOME = 30_000

# Минимально-допустимое значение age (возраст) в schemas
SCHEMAS_MIN_AGE = 0

# Максимально-допустимое значение age (возраст) в schemas
SCHEMAS_MAX_AGE = 120

# Минимально-допустимое значение monthly_income (доход) в schemas
SCHEMAS_MIN_MONTHLY_INCOME = 0

# Максимальное кол-во попыток запросов в ATTEMPTS_WINDOW (для pioneer)
MAX_ATTEMPTS_COUNT = 3

# Время, на которое дается MAX_ATTEMPTS_COUNT кол-во попыток (в сек.)
# (по истечении времени попытки восстанавливаются)
ATTEMPTS_WINDOW = 24 * 60 * 60

# Максимальное кол-во дней для проведения дополнительной проверки(для repeater)
PROFILE_CHANGE_DAYS = 30

# Подозрительный множитель роста monthly_income
INCOME_GROWTH_MULTIPLIER = 2

# Критичный множитель падения monthly_income
INCOME_FALL_MULTIPLIER = 0.5

# Эндпоинт data-service
USER_DATA_ENDPOINT: Final[str] = "/user-data"

# Ключ Redis
REDIS_KEY: Final[str] = "antifraud:attempts"

# Переменные для config
type Environment = Literal["dev", "test", "prod"]

DEFAULT_ENV: Final[Environment] = "dev"

ENV_VARIABLE: Final[str] = "APP_ENV"


class RejectionReason(StrEnum):
    """Причины отказа при антифрод-проверке."""

    AGE_BELOW_MINIMUM = "B1: Age is below minimum threshold (min: 18 years)."
    MONTHLY_INCOME_BELOW_MINIMUM = (
        "B2: Monthly income is below minimum threshold (min: 10,000 RUB)."
    )
    UNEMPLOYED_TYPE = "B3: Employment type is unemployed."
    DAILY_ATTEMPTS_EXCEEDING = (
        "P1: Daily application limit exceeded "
        "({count} applications in 24 hours). Max: 3."
    )
    PROPERTY_WITH_LOW_INCOME = (
        "P2: Property ownership with suspicious low income "
        "(income < 30,000 RUB)."
    )
    OVERDUE_LOAN = "R1: Account has overdue payments on previous loans."
    SUSPICIOUS_INCOME_INCREASING = (
        "R2.1: Significant income change detected "
        "(income increased by {percent}%)."
    )
    CRITICAL_INCOME_DECREASING = (
        "R2.2: Significant income change detected "
        "(income decreased by {percent}%)."
    )
    EMPLOYMENT_CHANGING = (
        "R2.3: Significant employment type change detected "
        "(employment type changed to {employment_type})."
    )
