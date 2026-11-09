from datetime import UTC, date, datetime, timedelta

import pytest
from pydantic import ValidationError

from app.constants import CLOSED, OPEN, PRIME_CREDIT
from app.schemas.loan_history import LoanRequestData
from tests.constants import VALID_LOAN_ID


class TestLoanHistory:
    """Корректная работа схемы LoanHistory."""

    def test_loan_history_accepts_valid_data(
            self, loan_history_factory
    ) -> None:
        """Схема корректно принимает валидные данные."""
        record = loan_history_factory()

        assert record.loan_id == VALID_LOAN_ID
        assert record.product_name == PRIME_CREDIT
        assert record.amount == 150_000
        assert record.term_days == 90
        assert record.status == CLOSED
        assert isinstance(record.issue_date, date)
        assert isinstance(record.close_date, date)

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
    def test_loan_history_rejects_invalid_loan_ids(
        self, loan_history_factory, loan_id
    ) -> None:
        """Схема корректно обрабатывает невалидные данные (loan_id)."""
        with pytest.raises(ValidationError):
            loan_history_factory(loan_id=loan_id)

    def test_loan_history_rejects_invalid_product_name(
        self, loan_history_factory
    ) -> None:
        """Схема корректно обрабатывает невалидные данные (product_name)."""
        with pytest.raises(ValidationError):
            loan_history_factory(product_name="qw")

    def test_loan_history_rejects_invalid_amount(
        self, loan_history_factory
    ) -> None:
        """Схема корректно обрабатывает невалидные данные (amount)."""
        with pytest.raises(ValidationError):
            loan_history_factory(amount=-1)

    def test_loan_history_rejects_invalid_term_days_data(
        self, loan_history_factory
    ) -> None:
        """Схема корректно обрабатывает невалидные данные (term_days)."""
        with pytest.raises(ValidationError):
            loan_history_factory(term_days=-30)

    @pytest.mark.parametrize(
        "status",
        [
            pytest.param("overdue", id="out_of_list"),
            pytest.param("", id="empty_status"),
            pytest.param("OPEN", id="uppercase_rejected"),
        ]
    )
    def test_loan_history_rejects_invalid_status_data(
        self, loan_history_factory, status: str,
    ) -> None:
        """Схема корректно обрабатывает невалидные данные (статус)."""
        with pytest.raises(ValidationError):
            loan_history_factory(status=status)

    def test_open_forbids_close_date(self, loan_history_factory) -> None:
        """close_date запрещён при status=open."""
        with pytest.raises(ValidationError):
            loan_history_factory(status=OPEN, close_date=date(2025, 10, 1))

    def test_rejected_close_date_before_issue_date(
        self, loan_history_factory
    ) -> None:
        """close_date < issue_date отклоняется."""
        today = datetime.now(tz=UTC).date()

        with pytest.raises(ValidationError):
            loan_history_factory(
                issue_date=today - timedelta(days=10),
                close_date=today - timedelta(days=30),
            )

    def test_closed_requires_close_date(self, loan_history_factory) -> None:
        """close_date обязателен при status=closed."""
        with pytest.raises(ValidationError):
            loan_history_factory(status=CLOSED, close_date=None)

    def test_loan_history_accepts_valid_close_date(
        self, loan_history_factory
    ) -> None:
        """
        Схема корректно принимает валидные данные
        close_date: none при status=open.
        """
        record = loan_history_factory(status=OPEN, close_date=None)

        assert record.status == OPEN
        assert record.close_date is None

    def test_issue_date_from_string_to_date(
            self, loan_history_factory
    ) -> None:
        """Строка с датой конвертируется в date."""
        record = loan_history_factory(issue_date="2000-01-01")

        assert isinstance(record.issue_date, date)

    @pytest.mark.parametrize(
        "loan_id",
        [
            VALID_LOAN_ID,
            "loan_70000000000_00000000000000",
            "loan_79999999999_99991231235959",
        ],
    )
    def test_loan_history_accept_valid_loan_ids(
        self, loan_history_factory, loan_id
    ) -> None:
        """Схема корректно принимает валидные данные (loan_id)."""
        assert loan_history_factory(loan_id=loan_id).loan_id == loan_id

    def test_loan_history_accept_valid_amount(
            self, loan_history_factory
    ) -> None:
        assert loan_history_factory(amount=0).amount == 0

    def test_loan_history_rejects_extra_field(
            self, loan_history_factory
    ) -> None:
        """Схема корректно обрабатывает(запрещает) дополнительные поля."""
        with pytest.raises(ValidationError):
            loan_history_factory(extra_field="extra_field")


class TestLoanRequestData:
    """Корректная работа схемы LoanRequestData."""

    def test_scheme_accepts_valid_data(self, loan_history_factory) -> None:
        """Схема корректно принимает валидные данные."""
        loan_history = loan_history_factory()
        record = LoanRequestData(**loan_history.model_dump())

        assert record.loan_id == VALID_LOAN_ID
        assert record.product_name == PRIME_CREDIT
        assert record.amount == 150_000
        assert record.term_days == 90
        assert record.status == CLOSED
        assert isinstance(record.issue_date, date)
        assert isinstance(record.close_date, date)

    def test_scheme_accepts_none_data(self) -> None:
        """Все поля, кроме loan_id, могут принимать None."""
        data = LoanRequestData(loan_id=VALID_LOAN_ID)
        assert data.product_name is None
        assert data.amount is None
        assert data.issue_date is None
        assert data.term_days is None
        assert data.status is None
        assert data.close_date is None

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
    def test_scheme_rejects_invalid_loan_ids(self, loan_id) -> None:
        """Схема корректно обрабатывает невалидные данные (loan_id)."""
        with pytest.raises(ValidationError):
            LoanRequestData(loan_id=loan_id)

    def test_loan_id_required(self) -> None:
        """Поле loan_id - обязательно."""
        with pytest.raises(ValidationError):
            LoanRequestData()   # type: ignore[call-arg]

    def test_scheme_rejects_extra_field(self, loan_history_factory) -> None:
        """Схема корректно обрабатывает(запрещает) дополнительные поля."""
        with pytest.raises(ValidationError):
            LoanRequestData(
                loan_id="loan_20250101_001",
                extra_field="extra_field"   # type: ignore[call-arg]
            )
