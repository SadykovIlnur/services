from typing import Any, Final, Literal


# Тип клиента
type FlowType = Literal["pioneer", "repeater"]

# Тип клиента (нового)
PIONEER: Final[FlowType] = "pioneer"

# Тип клиента (повторного)
REPEATER: Final[FlowType] = "repeater"

# Список кредитных продуктов (для pioneer-клиента)
PIONEER_CREDIT_PRODUCTS: list[dict[str, Any]] = [
    {
        "name": "MicroLoan",
        "max_amount": 3000,
        "term_days": 30,
        "interest_rate_daily": "2.00",
    },
    {
        "name": "QuickMoney",
        "max_amount": 15000,
        "term_days": 15,
        "interest_rate_daily": "2.50",
    },
    {
        "name": "ConsumerLoan",
        "max_amount": 50000,
        "term_days": 90,
        "interest_rate_daily": "1.50",
    },
]

# Список кредитных продуктов (для repeater-клиента)
REPEATER_CREDIT_PRODUCTS: list[dict[str, Any]] = [
    {
        "name": "LoyaltyLoan",
        "max_amount": 50000,
        "term_days": 60,
        "interest_rate_daily": "1.80",
    },
    {
        "name": "AdvantagePlus",
        "max_amount": 120000,
        "term_days": 90,
        "interest_rate_daily": "1.60",
    },
    {
        "name": "PrimeCredit",
        "max_amount": 240000,
        "term_days": 120,
        "interest_rate_daily": "1.40",
    },
]

# Паттерн телефонного номера
PHONE_PATTERN = r"^7\d{10}$"


# Эндпоинты клиентов
USER_DATA_ENDPOINT: Final[str] = "/user-data"
PRODUCTS_ENDPOINT: Final[str] = "/api/products"

# Ключ Redis
REDIS_KEY: Final[str] = "flow-selection:products"

# Переменные для config
type Environment = Literal["dev", "test", "prod"]

DEFAULT_ENV: Final[Environment] = "dev"

ENV_VARIABLE: Final[str] = "APP_ENV"


# Переменные инструментов мониторинга

# Эндпоинты, которые не нужно учитывать в метриках
EXCLUDED_HANDLERS = (
    "/metrics",
    "/flow-selection/health",
    "/flow-selection/docs",
    "/flow-selection/redoc",
    "/flow-selection/openapi.json",
)

# Название сервиса
SERVICE_NAME = "flow-selection-service"

DEFAULT_OTLP_ENDPOINT = "http://otel-collector:4317"
