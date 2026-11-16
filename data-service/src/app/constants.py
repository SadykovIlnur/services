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

# Тип клиента
type FlowType = Literal["pioneer", "repeater"]

# Тип клиента (нового)
PIONEER: Final[FlowType] = "pioneer"

# Тип клиента (повторного)
REPEATER: Final[FlowType] = "repeater"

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

# Поля обязательные для создания LoanHistory.
ALL_CREATE_FIELDS: tuple[str, ...] = (*CREATE_SIGNAL_FIELDS, "status")


# Kafka

# Тип событий Kafka
type EventType = Literal["pioneer_accepted", "repeater_accepted"]

# Событие accepted (pioneer)
PIONEER_ACCEPTED: Final[EventType] = "pioneer_accepted"

# Событие accepted (repeater)
REPEATER_ACCEPTED: Final[EventType] = "repeater_accepted"

# Версия сообщения
KAFKA_MESSAGE_VERSION: Final[int] = 1

# Время sleep перед повторной обработкой сообщения после ошибки(в сек)
TIMESLEEP = 1.0

# Параметры в models

# Максимальная длина поля phone
PHONE_LENGTH = 11

# Максимальная длина поля employment_type
EMPLOYMENT_TYPE_LENGTH = 20

# Максимальная длина поля loan_id
LOAN_ID_LENGTH = 31

# Максимальная длина поля product_name
PRODUCT_NAME_LENGTH = 30

# Максимальная длина поля status
STATUS_LENGTH = 10

# Максимальная длина поля flow_type
FLOW_TYPE_LENGTH = 10

# Переменные для config
type Environment = Literal["dev", "test", "prod"]

DEFAULT_ENV: Final[Environment] = "dev"

ENV_VARIABLE: Final[str] = "APP_ENV"


# Переменные инструментов мониторинга

# Эндпоинты, которые не нужно учитывать в метриках
EXCLUDED_HANDLERS = (
    "/metrics",
    "/data-service/health",
    "/data-service/docs",
    "/data-service/redoc",
    "/data-service/openapi.json",
)

# Название сервиса
SERVICE_NAME = "data-service"

DEFAULT_OTLP_ENDPOINT = "http://otel-collector:4317"
