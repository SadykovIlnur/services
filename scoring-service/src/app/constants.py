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

# Паттерн телефонного номера
PHONE_PATTERN = r"^7\d{10}$"

# Минимально-допустимое значение age (возраст) для скоринга
MIN_AGE = 18

# Минимально-допустимое значение monthly_income (доход) для скоринга
MIN_MONTHLY_INCOME = 10_000

# Минимально-допустимое значение age (возраст) в schemas
SCHEMAS_MIN_AGE = 0

# Максимально-допустимое значение age (возраст) в schemas
SCHEMAS_MAX_AGE = 120

# Минимально-допустимое значение monthly_income (доход) в schemas
SCHEMAS_MIN_MONTHLY_INCOME = 0

CREDIT_PRODUCT_MIN_SCORES = {
    "MicroLoan": 5,
    "QuickMoney": 7,
    "ConsumerLoan": 9,
}
