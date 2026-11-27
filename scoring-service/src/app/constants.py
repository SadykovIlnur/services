from typing import Final, Literal


# Тип решения скоринга
type DecisionType = Literal["accepted", "rejected"]

# Тип решения скоринга (успех)
ACCEPTED: Final[DecisionType] = "accepted"

# Тип решения скоринга (отказ)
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

# Тип клиента
type FlowType = Literal["pioneer", "repeater"]

# Тип клиента (нового)
PIONEER: Final[FlowType] = "pioneer"

# Тип клиента (повторного)
REPEATER: Final[FlowType] = "repeater"

# Паттерн телефонного номера
PHONE_PATTERN = r"^7\d{10}$"

# Паттерн уникального идентификатора записи займа
# Формат: loan_{phone}_{timestamp}
LOAN_ID_PATTERN = r"^loan_7\d{10}_\d{14}$"

# Формат: {timestamp} из LOAN_ID_PATTERN
LOAN_ID_TIMESTAMP_FORMAT = "%Y%m%d%H%M%S"

# Минимально-допустимое значение age (возраст) в schemas
SCHEMAS_MIN_AGE = 0

# Максимально-допустимое значение age (возраст) в schemas
SCHEMAS_MAX_AGE = 120

# Минимально-допустимое значение monthly_income (доход) в schemas
SCHEMAS_MIN_MONTHLY_INCOME = 0

# Названия кредитных продуктов
MICRO_LOAN = "MicroLoan"
QUICK_MONEY = "QuickMoney"
CONSUMER_LOAN = "ConsumerLoan"
LOYALTY_LOAN = "LoyaltyLoan"
ADVANTAGE_PLUS = "AdvantagePlus"
PRIME_CREDIT = "PrimeCredit"

# Минимальные баллы для продуктов (pioneer)
PIONEER_CREDIT_PRODUCT_MIN_SCORES = {
    MICRO_LOAN: 5,
    QUICK_MONEY: 7,
    CONSUMER_LOAN: 9,
}

# Минимальные баллы для продуктов (repeater)
REPEATER_CREDIT_PRODUCT_MIN_SCORES = {
    LOYALTY_LOAN: 6,
    ADVANTAGE_PLUS: 8,
    PRIME_CREDIT: 10,
}

# Правила скоринга(min значение, max значение, кол-во баллов)

# Баллы за возраст
AGE_SCORES = (
    (18, 25, 1),
    (26, 40, 3),
    (41, None, 2),
)

# Баллы за доход
MONTHLY_INCOME_SCORES = (
    (10_000, 29_999, 1),
    (30_000, 49_999, 2),
    (50_000, None, 3),
)

# Баллы за тип занятости
EMPLOYMENT_TYPE_SCORES = {
    UNEMPLOYED: 0,
    FREELANCE: 1,
    FULL_TIME: 3,
}

# Баллы за наличие недвижимости
HAS_PROPERTY_SCORES = {
    True: 2,
    False: 0,
}

# Баллы за возраст первого кредита
CREDIT_HISTORY_AGE_SCORES = ((366, None, 3),)

# Баллы за сумму последнего кредита
LAST_CREDIT_AMOUNT_SCORES = (
    (100_001, None, 3),
    (50_000, 100_000, 2),
    (0, 49_999, 1),
)

# Эндпоинт data-service
USER_DATA_ENDPOINT: Final[str] = "/user-data"

# Kafka

# Тип событий Kafka
type EventType = Literal["pioneer_accepted", "repeater_accepted"]

# Событие accepted (pioneer)
PIONEER_ACCEPTED: Final[EventType] = "pioneer_accepted"

# Событие accepted (repeater)
REPEATER_ACCEPTED: Final[EventType] = "repeater_accepted"

# Версия сообщения
KAFKA_MESSAGE_VERSION: Final[int] = 1

# Максимальное время попытки отправки сообщения (в мл.сек.)
KAFKA_REQUEST_TIMEOUT_MS: Final[int] = 10_000

# Переменные для config
type Environment = Literal["dev", "test", "prod"]

DEFAULT_ENV: Final[Environment] = "dev"

ENV_VARIABLE: Final[str] = "APP_ENV"


# Переменные инструментов мониторинга

# Эндпоинты, которые не нужно учитывать в метриках
EXCLUDED_HANDLERS = (
    "/metrics",
    "/scoring/health",
    "/scoring/docs",
    "/scoring/redoc",
    "/scoring/openapi.json",
)

# Название сервиса
SERVICE_NAME = "scoring-service"

DEFAULT_OTLP_ENDPOINT = "http://otel-collector:4317"

# antifraud-service
# Тип решения антифродинга
type AntifraudDecisionType = Literal["passed", "rejected"]

# Тип решения антифродинга (успех)
ANTIFRAUD_PASSED: Final[AntifraudDecisionType] = "passed"

# Тип решения антифродинга (отказ)
ANTIFRAUD_REJECTED: Final[AntifraudDecisionType] = "rejected"

# Эндпоинты antifraud-service
ANTIFRAUD_PIONEER_ENDPOINT: Final[str] = "/api/antifraud/pioneer/check"
ANTIFRAUD_REPEATER_ENDPOINT: Final[str] = "/api/antifraud/repeater/check"
