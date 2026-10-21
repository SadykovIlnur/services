from datetime import date

import pytest
from pydantic import ValidationError

from app.constants import ADVANTAGE_PLUS, CLOSED, OPEN


def test_credit_history_accepts_valid_data(credit_history_factory) -> None:
    """Схема корректно принимает валидные данные."""
    record = credit_history_factory()
    assert record.product_name == ADVANTAGE_PLUS
    assert record.amount == 100_000
    assert isinstance(record.issue_date, date)
    assert record.term_days == 30
    assert record.status == CLOSED
    assert record.close_date is not None
    assert isinstance(record.issue_date, date)


def test_credit_history_rejects_invalid_amount(credit_history_factory) -> None:
    """Схема корректно обрабатывает невалидные данные (amount)."""
    with pytest.raises(ValidationError):
        credit_history_factory(amount=-100_000)


def test_credit_history_rejects_invalid_term_days_data(
        credit_history_factory
) -> None:
    """Схема корректно обрабатывает невалидные данные (term_days)."""
    with pytest.raises(ValidationError):
        credit_history_factory(term_days=-30)


@pytest.mark.parametrize("status", ["overdue", "", "OPEN"])
def test_credit_history_rejects_invalid_status_data(
    credit_history_factory, status: str,
) -> None:
    """Схема корректно обрабатывает невалидные данные (статус)."""
    with pytest.raises(ValidationError):
        credit_history_factory(status=status)


def test_credit_history_accepts_valid_close_date(
        credit_history_factory
) -> None:
    """Схема корректно принимает валидные данные close_date: none."""
    record = credit_history_factory(status=OPEN, close_date=None)
    assert record.status == OPEN
    assert record.close_date is None


def test_issue_date_from_string_to_date(
    credit_history_factory,
) -> None:
    """Строка с датой конвертируется в date."""
    record = credit_history_factory(issue_date="2000-01-01")
    assert isinstance(record.issue_date, date)


def test_credit_history_rejects_extra_field(credit_history_factory) -> None:
    """Схема корректно обрабатывает(запрещает) дополнительные поля."""
    with pytest.raises(ValidationError):
        credit_history_factory(extra_field="extra_field")
