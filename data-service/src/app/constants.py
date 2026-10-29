from typing import Final, Literal


# Тип занятости
type EmploymentType = Literal["freelance", "full_time"]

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

# Поля в кредитной истории, разрешенные для изменеия.
UPDATE_LOAN_FIELDS: frozenset[str] = frozenset({"status", "close_date"})

# Паттерн телефонного номера
PHONE_PATTERN = r"^7\d{10}$"

# Паттерн уникального идентификатора записи займа
# Формат: loan_{phone}_{timestamp}
LOAN_ID_PATTERN = r"^loan_7\d{10}_\d{14}$"

# Минимально-допустимое значение age (возраст) в schemas
SCHEMAS_MIN_AGE = 0

# Максимально-допустимое значение age (возраст) в schemas
SCHEMAS_MAX_AGE = 120

# Минимально-допустимое значение monthly_income (доход) в schemas
SCHEMAS_MIN_MONTHLY_INCOME = 0

# Минимально-допустимая длина названия кредитного продукта
MIN_LENGTH_PRODUCT_NAME = 3

# Названия кредитных продуктов
PRIME_CREDIT = "PrimeCredit"

# Поля, сигнализирующие о создании новой записи.
CREATE_SIGNAL_FIELDS: tuple[str, ...] = (
    "product_name",
    "amount",
    "issue_date",
    "term_days",
)

# Поля обязательные для создания.
ALL_CREATE_FIELDS: tuple[str, ...] = (*CREATE_SIGNAL_FIELDS, "status")
