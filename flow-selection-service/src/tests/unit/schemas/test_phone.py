import pytest
from pydantic import ValidationError

from app.schemas.phone import PhoneRequest


@pytest.mark.parametrize(
    "phone",
    [
        pytest.param("79123456789", id="valid_typical_number"),
        pytest.param("70000000000", id="valid_all_zeros"),
    ],
)
def test_phone_request_accepts_valid_data(phone: str) -> None:
    """Схема корректно принимает валидные данные."""
    assert PhoneRequest(phone=phone).phone == phone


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
def test_phone_request_rejects_invalid_data(phone: str) -> None:
    """Схема корректно обрабатывает невалидные данные."""
    with pytest.raises(ValidationError):
        PhoneRequest(phone=phone)
