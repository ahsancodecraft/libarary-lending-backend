from datetime import datetime, timedelta, timezone
from decimal import Decimal
import pytest

from app.services.book_service import (
    BookHasActiveLoansError,
    BookNotFoundError,
    BookService,
    DuplicateIsbnError,
    InvalidInventoryError,
)
from app.services.loan_service import (
    BookUnavailableError,
    DuplicateActiveLoanError,
    LoanAlreadyReturnedError,
    LoanForbiddenError,
    LoanService,
)


class InMemoryBookRepo:
    def __init__(self) -> None:
        self.books: dict[int, dict[str, object]] = {}
        self.active_loans_by_book: dict[int, int] = {}
        self._next_id = 1

    def get_by_id(self, book_id: int) -> dict[str, object] | None:
        return self.books.get(book_id)

    def get_by_id_for_update(self, book_id: int) -> dict[str, object] | None:
        return self.books.get(book_id)

    def get_by_isbn(self, isbn: str) -> dict[str, object] | None:
        for book in self.books.values():
            if book["isbn"] == isbn:
                return book
        return None

    def list_books(
        self,
        title: str | None = None,
        author: str | None = None,
        available_only: bool = False,
    ) -> list[dict[str, object]]:
        items = list(self.books.values())
        if title:
            items = [b for b in items if title.lower() in str(b["title"]).lower()]
        if author:
            items = [b for b in items if author.lower() in str(b["author"]).lower()]
        if available_only:
            items = [b for b in items if int(b["available_copies"]) > 0]
        return items

    def save(self, book: dict[str, object]) -> dict[str, object]:
        if "id" not in book or book["id"] is None:
            book["id"] = self._next_id
            self._next_id += 1
        self.books[int(book["id"])] = book
        return book

    def delete(self, book: dict[str, object]) -> None:
        self.books.pop(int(book["id"]), None)

    def count_active_loans(self, book_id: int) -> int:
        return self.active_loans_by_book.get(book_id, 0)


class InMemoryLoanRepo:
    def __init__(self, book_repo: InMemoryBookRepo) -> None:
        self.book_repo = book_repo
        self.loans: dict[int, dict[str, object]] = {}
        self._next_id = 1

    def get_by_id(self, loan_id: int) -> dict[str, object] | None:
        return self.loans.get(loan_id)

    def get_by_id_for_update(self, loan_id: int) -> dict[str, object] | None:
        return self.loans.get(loan_id)

    def get_active_loan_for_user_and_book(
        self,
        user_id: int,
        book_id: int,
    ) -> dict[str, object] | None:
        for loan in self.loans.values():
            if (
                loan["user_id"] == user_id
                and loan["book_id"] == book_id
                and loan["status"] in {"ACTIVE", "OVERDUE"}
            ):
                return loan
        return None

    def list_by_user(self, user_id: int) -> list[dict[str, object]]:
        return [loan for loan in self.loans.values() if loan["user_id"] == user_id]

    def save(self, loan: dict[str, object]) -> dict[str, object]:
        if "id" not in loan or loan["id"] is None:
            loan["id"] = self._next_id
            self._next_id += 1
        self.loans[int(loan["id"])] = loan

        book_id = int(loan["book_id"])
        active_count = sum(
            1
            for item in self.loans.values()
            if int(item["book_id"]) == book_id and item["status"] in {"ACTIVE", "OVERDUE"}
        )
        self.book_repo.active_loans_by_book[book_id] = active_count
        return loan


def test_book_service_create_duplicate_isbn_and_delete_guard() -> None:
    repo = InMemoryBookRepo()
    service = BookService(repo)

    book = service.create_book(
        category_id=1,
        isbn="978-0132350884",
        title="Clean Code",
        author="Robert C. Martin",
        total_copies=2,
    )
    assert book["available_copies"] == 2

    with pytest.raises(DuplicateIsbnError):
        service.create_book(
            category_id=1,
            isbn="978-0132350884",
            title="Duplicate",
            author="Author",
            total_copies=1,
        )

    repo.active_loans_by_book[int(book["id"])] = 1
    with pytest.raises(BookHasActiveLoansError):
        service.delete_book(int(book["id"]))


def test_book_service_update_copies_blocks_below_borrowed() -> None:
    repo = InMemoryBookRepo()
    service = BookService(repo)
    book = service.create_book(1, "978-0201616224", "Pragmatic Programmer", "Hunt", 3)
    book["available_copies"] = 1  # 2 copies currently borrowed

    with pytest.raises(InvalidInventoryError):
        service.update_copies(int(book["id"]), new_total_copies=1)

    updated = service.update_copies(int(book["id"]), new_total_copies=4)
    assert updated["total_copies"] == 4
    assert updated["available_copies"] == 2

def test_loan_service_borrow_blocks_zero_stock_and_duplicate_active_loan() -> None:
    book_repo = InMemoryBookRepo()
    loan_repo = InMemoryLoanRepo(book_repo)
    book_service = BookService(book_repo)
    loan_service = LoanService(book_repo, loan_repo)

    book = book_service.create_book(1, "978-0134494166", "Clean Architecture", "Martin", 2)
    start_time = datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc)

    loan = loan_service.borrow_book(user_id=10, book_id=int(book["id"]), now=start_time)
    assert loan["status"] == "ACTIVE"
    assert loan["due_date"] == start_time + timedelta(days=14)
    assert book["available_copies"] == 1

    with pytest.raises(DuplicateActiveLoanError):
        loan_service.borrow_book(user_id=10, book_id=int(book["id"]), now=start_time)

    second_loan = loan_service.borrow_book(user_id=11, book_id=int(book["id"]), now=start_time)
    assert second_loan["status"] == "ACTIVE"
    assert book["available_copies"] == 0

    with pytest.raises(BookUnavailableError):
        loan_service.borrow_book(user_id=12, book_id=int(book["id"]), now=start_time)


def test_loan_service_return_late_fine_and_blocks_double_return() -> None:
    book_repo = InMemoryBookRepo()
    loan_repo = InMemoryLoanRepo(book_repo)
    book_service = BookService(book_repo)
    loan_service = LoanService(book_repo, loan_repo)

    book = book_service.create_book(1, "978-1491950357", "Designing Data-Intensive Apps", "Kleppmann", 1)
    borrowed_at = datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc)
    loan = loan_service.borrow_book(user_id=20, book_id=int(book["id"]), now=borrowed_at)

    with pytest.raises(LoanForbiddenError):
        loan_service.return_book(
            loan_id=int(loan["id"]),
            actor_user_id=99,
            actor_role="MEMBER",
            now=borrowed_at + timedelta(days=2),
        )

    returned_at = borrowed_at + timedelta(days=16)
    returned_loan = loan_service.return_book(
        loan_id=int(loan["id"]),
        actor_user_id=20,
        actor_role="MEMBER",
        now=returned_at,
    )
    assert returned_loan["status"] == "RETURNED_LATE"
    assert returned_loan["fine_amount"] == Decimal("3.00")
    assert book["available_copies"] == 1

    with pytest.raises(LoanAlreadyReturnedError):
        loan_service.return_book(
            loan_id=int(loan["id"]),
            actor_user_id=20,
            actor_role="MEMBER",
            now=returned_at + timedelta(hours=1),
        )
    assert book["available_copies"] == 1