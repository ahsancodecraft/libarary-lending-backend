from datetime import datetime, timedelta, timezone
import pytest

from app.domain.inventory import BookInventory
from app.domain.loan import LoanRecord


def test_inventory_prevents_negative_stock() -> None:
    book = BookInventory(
        book_id=1,
        isbn="978-0132350884",
        title="Clean Code",
        total_copies=1,
        available_copies=1,
    )
    book.checkout_copy()
    assert book.available_copies == 0

    with pytest.raises(ValueError, match="No copies available"):
        book.checkout_copy()


def test_inventory_validates_initial_bounds() -> None:
    with pytest.raises(ValueError, match="Total copies must be positive"):
        BookInventory(1, "978-0132350884", "Clean Code", total_copies=0, available_copies=0)

    with pytest.raises(ValueError, match="Available copies out of valid bounds"):
        BookInventory(1, "978-0132350884", "Clean Code", total_copies=2, available_copies=3)

    with pytest.raises(ValueError, match="Available copies out of valid bounds"):
        BookInventory(1, "978-0132350884", "Clean Code", total_copies=2, available_copies=-1)


def test_inventory_prevents_exceeding_total_copies_on_return() -> None:
    book = BookInventory(
        book_id=1,
        isbn="978-0132350884",
        title="Clean Code",
        total_copies=2,
        available_copies=2,
    )

    with pytest.raises(ValueError, match="Cannot exceed total catalog copies"):
        book.return_copy()


def test_loan_sets_14_day_due_date_and_transitions_to_returned() -> None:
    book = BookInventory(
        book_id=10,
        isbn="978-0201616224",
        title="The Pragmatic Programmer",
        total_copies=3,
        available_copies=3,
    )
    borrowed_at = datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc)
    loan = LoanRecord(loan_id=100, user_id=5, book_id=10, borrowed_at=borrowed_at)

    assert loan.status == "ACTIVE"
    assert loan.due_date == borrowed_at + timedelta(days=14)

    book.checkout_copy()
    assert book.available_copies == 2

    on_time_return = borrowed_at + timedelta(days=10)
    loan.mark_returned(inventory=book, returned_at=on_time_return)

    assert loan.status == "RETURNED"
    assert loan.returned_at == on_time_return
    assert book.available_copies == 3


def test_loan_late_return_and_blocks_double_return() -> None:
    book = BookInventory(
        book_id=11,
        isbn="978-0134494166",
        title="Clean Architecture",
        total_copies=1,
        available_copies=1,
    )
    borrowed_at = datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc)
    loan = LoanRecord(loan_id=101, user_id=7, book_id=11, borrowed_at=borrowed_at)
    book.checkout_copy()

    late_return = borrowed_at + timedelta(days=16)
    loan.mark_returned(inventory=book, returned_at=late_return)

    assert loan.status == "RETURNED_LATE"
    assert book.available_copies == 1

    with pytest.raises(ValueError, match="Loan has already been returned"):
        loan.mark_returned(inventory=book, returned_at=late_return + timedelta(hours=1))
    assert book.available_copies == 1