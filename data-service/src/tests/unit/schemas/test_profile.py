import pytest
from pydantic import ValidationError

from app.constants import (
    FREELANCE,
    FULL_TIME,
    SCHEMAS_MAX_AGE,
    SCHEMAS_MIN_AGE,
    SCHEMAS_MIN_MONTHLY_INCOME
)


def test_profile_accepts_valid_data(profile_factory):
    """Схема корректно принимает валидные данные."""
    profile = profile_factory()

    assert profile.age == 28
    assert profile.monthly_income == 45_000
    assert profile.employment_type == FULL_TIME
    assert profile.has_property is True


@pytest.mark.parametrize(
    "age",
    [
        pytest.param(SCHEMAS_MIN_AGE - 1, id="one_below_min"),
        pytest.param(SCHEMAS_MAX_AGE + 1, id="one_above_max"),
        pytest.param(-5, id="negative"),
    ],
)
def test_profile_rejects_invalid_age_data(profile_factory, age) -> None:
    """Схема корректно обрабатывает невалидные данные (возраст)."""
    with pytest.raises(ValidationError):
        profile_factory(age=age)


def test_profile_rejects_invalid_monthly_income_data(profile_factory) -> None:
    """Схема корректно обрабатывает невалидные данные (доход)."""
    with pytest.raises(ValidationError):
        profile_factory(monthly_income=-10_000)


@pytest.mark.parametrize(
    "employment_type",
    [
        pytest.param("employed", id="employed_not_supported"),
        pytest.param("part_time", id="part_time_not_supported"),
        pytest.param("", id="empty"),
        pytest.param("FULL_TIME", id="uppercase_rejected"),
    ],
)
def test_profile_rejects_invalid_employment_type_data(
    profile_factory, employment_type: str
) -> None:
    """Схема корректно обрабатывает невалидные данные (тип занятости)."""
    with pytest.raises(ValidationError):
        profile_factory(employment_type=employment_type)


@pytest.mark.parametrize(
    "age",
    [
        pytest.param(SCHEMAS_MIN_AGE, id="min_boundary"),
        pytest.param(SCHEMAS_MIN_AGE + 1, id="one_above_min"),
        pytest.param(SCHEMAS_MAX_AGE - 1, id="one_below_max"),
        pytest.param(SCHEMAS_MAX_AGE, id="max_boundary"),
    ],
)
def test_valid_age_boundaries(profile_factory, age: int) -> None:
    """Проверка пограничных значений (возраст)."""
    assert profile_factory(age=age).age == age


def test_valid_monthly_income_boundaries(profile_factory) -> None:
    """Проверка пограничных значений (доход)."""
    profile = profile_factory(monthly_income=SCHEMAS_MIN_MONTHLY_INCOME)

    assert profile.monthly_income == SCHEMAS_MIN_MONTHLY_INCOME


@pytest.mark.parametrize(
    "employment_type", [FREELANCE, FULL_TIME]
)
def test_profile_accepts_valid_employment_types(
    profile_factory, employment_type: str
) -> None:
    """Схема корректно принимает валидные данные employment_type."""
    profile = profile_factory(employment_type=employment_type)

    assert profile.employment_type == employment_type


def test_extra_field_forbidden(profile_factory) -> None:
    """Схема корректно обрабатывает(запрещает) дополнительные поля."""
    with pytest.raises(ValidationError):
        profile_factory(unknown_field="value")
