from datetime import date, timedelta

import pytest
from pydantic import ValidationError

from app.constants import CLOSED, OPEN
from app.schemas.credit_history import CreditHistory
from tests.helpers import today as _today


def test_credit_history_accepts_valid_data(credit_history_factory) -> None:
    """Схема корректно принимает валидные данные."""
    record = credit_history_factory()

    assert record.product_name == "MicroLoan"
    assert record.amount == 100_000
    assert isinstance(record.issue_date, date)
    assert record.term_days == 30
    assert record.status == CLOSED
    assert record.close_date is not None
    assert isinstance(record.close_date, date)
    assert record.loan_id == "loan_79123456789_20240115120000"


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


@pytest.mark.parametrize(
    "status",
    [
        pytest.param("overdue", id="out_of_list"),
        pytest.param("", id="empty_status"),
        pytest.param("OPEN", id="uppercase_rejected"),
    ]
)
def test_credit_history_rejects_invalid_status_data(
    credit_history_factory, status: str,
) -> None:
    """Схема корректно обрабатывает невалидные данные (статус)."""
    with pytest.raises(ValidationError):
        credit_history_factory(status=status)


@pytest.mark.parametrize(
    "loan_id",
    [
        pytest.param("", id="empty_string"),
        pytest.param(
            "loan_79123456789_2024011512000", id="timestamp_too_short"
        ),
        pytest.param(
            "loan_79123456789_202401151200001", id="timestamp_too_long"
        ),
        pytest.param(
            "loan_7912345678_20240115120000", id="phone_10_digits"
        ),
        pytest.param(
            "loan_99123456789_20240115120000", id="phone_not_start_with_7"
        ),
        pytest.param(
            "79123456789_20240115120000", id="missing_loan_prefix"
        ),
        pytest.param(
            "loan-79123456789-20240115120000", id="invalid_separators"
        ),
    ],
)
def test_credit_history_rejects_invalid_loan_id(
    credit_history_factory, loan_id: str
) -> None:
    """Схема корректно обрабатывает невалидные данные (loan_id)."""
    with pytest.raises(ValidationError):
        credit_history_factory(loan_id=loan_id)


def test_boundary_amount(credit_history_factory) -> None:
    """amount = 0 допустимо."""
    record = credit_history_factory(amount=0)

    assert record.amount == 0


def test_boundary_term_days(credit_history_factory) -> None:
    """term_days = 0 допустимо."""
    record = credit_history_factory(term_days=0)

    assert record.term_days == 0


def test_closed_requires_close_date(credit_history_factory) -> None:
    """close_date обязателен при status=closed."""
    with pytest.raises(ValidationError):
        credit_history_factory(status=CLOSED, close_date=None)


def test_open_forbids_close_date(credit_history_factory) -> None:
    """close_date запрещён при status=open."""
    with pytest.raises(ValidationError):
        credit_history_factory(status=OPEN, close_date=date(2024, 1, 1))


def test_rejected_close_date_before_issue_date(credit_history_factory) -> None:
    """close_date < issue_date отклоняется."""
    today = _today()

    with pytest.raises(ValidationError):
        credit_history_factory(
            issue_date=today - timedelta(days=10),
            close_date=today - timedelta(days=30),
        )


def test_credit_history_accepts_valid_close_date(
        credit_history_factory
) -> None:
    """
    Схема корректно принимает валидные данные
    close_date: none при status=open.
    """
    record = credit_history_factory(status=OPEN, close_date=None)

    assert record.status == OPEN
    assert record.close_date is None


def test_close_date_equal_issue_date(credit_history_factory) -> None:
    """close_date == issue_date допустимо."""
    today = _today()
    record = credit_history_factory(
        issue_date=today - timedelta(days=10),
        close_date=today - timedelta(days=10),
    )

    assert record.close_date == record.issue_date


def test_issue_date_from_string_to_date(credit_history_factory) -> None:
    """Строка с датой конвертируется в date."""
    record = credit_history_factory(issue_date="2000-01-01")

    assert record.issue_date == date(2000, 1, 1)


def test_credit_history_rejects_extra_field(credit_history_factory) -> None:
    """Схема корректно обрабатывает(запрещает) дополнительные поля."""
    with pytest.raises(ValidationError):
        credit_history_factory(extra_field="extra_field")


@pytest.mark.parametrize(
    "field",
    ["loan_id", "product_name", "amount", "issue_date", "term_days", "status"],
)
def test_credit_history_requires_field(field: str) -> None:
    """Все обязательные поля CreditHistory обязательны."""
    today = _today()
    loan_record = {
        "loan_id": "loan_79123456789_20240115120000",
        "product_name": "MicroLoan",
        "amount": 100_000,
        "issue_date": today - timedelta(days=100),
        "term_days": 30,
        "status": CLOSED,
        "close_date": today - timedelta(days=75),
    }
    del loan_record[field]
    with pytest.raises(ValidationError):
        CreditHistory.model_validate(loan_record)
