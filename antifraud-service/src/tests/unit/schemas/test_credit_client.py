import pytest
from pydantic import ValidationError

from app.constants import (
    FREELANCE,
    FULL_TIME,
    SCHEMAS_MAX_AGE,
    SCHEMAS_MIN_AGE,
    SCHEMAS_MIN_MONTHLY_INCOME,
    UNEMPLOYED,
)
from app.schemas.credit_client import UserData
from tests.constants import PHONE
from tests.helpers import make_user_data


def test_user_data_accepts_valid_data(user_data_factory) -> None:
    """Схема корректно принимает валидные данные."""
    user_data = user_data_factory()

    assert user_data.phone == PHONE
    assert user_data.age == 28
    assert user_data.monthly_income == 45_000
    assert user_data.employment_type == FULL_TIME
    assert user_data.has_property is True


@pytest.mark.parametrize(
    "phone",
    [
        pytest.param("7123456789", id="10_digits"),
        pytest.param("712345678910", id="12_digits"),
        pytest.param("99123456789", id="first_digit_not_7"),
        pytest.param("7qwertyuiop", id="non_digits"),
        pytest.param("", id="no_phone"),
    ],
)
def test_user_data_rejects_invalid_phone_data(
    user_data_factory, phone: str
) -> None:
    """Схема корректно обрабатывает невалидные данные (номер телефона)."""
    with pytest.raises(ValidationError):
        user_data_factory(phone=phone)


@pytest.mark.parametrize(
    "age",
    [
        pytest.param(SCHEMAS_MIN_AGE - 1, id="one_below_min"),
        pytest.param(SCHEMAS_MAX_AGE + 1, id="one_above_max"),
        pytest.param(-5, id="negative"),
    ],
)
def test_user_data_rejects_invalid_age_data(
    user_data_factory, age: int
) -> None:
    """Схема корректно обрабатывает невалидные данные (возраст)."""
    with pytest.raises(ValidationError):
        user_data_factory(age=age)


def test_user_data_rejects_invalid_monthly_income_data(
    user_data_factory
) -> None:
    """Схема корректно обрабатывает невалидные данные (доход)."""
    with pytest.raises(ValidationError):
        user_data_factory(monthly_income=-10_000)


@pytest.mark.parametrize(
    "employment_type",
    [
        pytest.param("employed", id="employed_not_supported"),
        pytest.param("part_time", id="part_time_not_supported"),
        pytest.param("", id="empty"),
        pytest.param("FULL_TIME", id="uppercase_rejected"),
    ],
)
def test_user_data_rejects_invalid_employment_type_data(
    user_data_factory, employment_type: str
) -> None:
    """Схема корректно обрабатывает невалидные данные (тип занятости)."""
    with pytest.raises(ValidationError):
        user_data_factory(employment_type=employment_type)


@pytest.mark.parametrize(
    "age",
    [
        pytest.param(SCHEMAS_MIN_AGE, id="min_boundary"),
        pytest.param(SCHEMAS_MIN_AGE + 1, id="one_above_min"),
        pytest.param(SCHEMAS_MAX_AGE - 1, id="one_below_max"),
        pytest.param(SCHEMAS_MAX_AGE, id="max_boundary"),
    ],
)
def test_valid_age_boundaries(user_data_factory, age: int) -> None:
    """Проверка пограничных значений (возраст)."""
    user_data = user_data_factory(age=age)

    assert user_data.age == age


def test_valid_monthly_income_boundaries(user_data_factory) -> None:
    """Проверка пограничных значений (доход)."""
    user_data = user_data_factory(monthly_income=SCHEMAS_MIN_MONTHLY_INCOME)

    assert user_data.monthly_income == SCHEMAS_MIN_MONTHLY_INCOME


@pytest.mark.parametrize(
    "employment_type",
    [
        pytest.param(UNEMPLOYED, id="unemployed"),
        pytest.param(FREELANCE, id="freelance"),
        pytest.param(FULL_TIME, id="full_time"),
    ],
)
def test_user_data_accepts_valid_employment_types(
    user_data_factory, employment_type: str
) -> None:
    """Схема корректно принимает валидные данные employment_type."""
    user_data = user_data_factory(employment_type=employment_type)

    assert user_data.employment_type == employment_type


def test_extra_field_forbidden(user_data_factory) -> None:
    """Схема корректно обрабатывает(запрещает) дополнительные поля."""
    with pytest.raises(ValidationError):
        user_data_factory(extra_field="extra_field")


@pytest.mark.parametrize(
    "field",
    ["phone", "age", "monthly_income", "employment_type", "has_property"],
)
def test_user_data_requires_field(field: str) -> None:
    """Все поля UserData обязательны."""
    user_data = make_user_data()
    del user_data[field]
    with pytest.raises(ValidationError):
        UserData(**user_data)
