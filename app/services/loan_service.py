from datetime import datetime, timedelta, timezone
from decimal import Decimal

from app.domain.fine_policy import FinePolicy, StandardDailyFinePolicy
from app.repositories.book_repo import BookRepository
from app.repositories.loan_repo import LoanRepository


class LoanError(Exception):
    """Base domain-service error for book lending and return workflows."""


class LoanBookNotFoundError(LoanError):
    """Raised when the target book for borrowing does not exist."""


class BookUnavailableError(LoanError):
    """Raised when no copies of the requested book are available."""


class DuplicateActiveLoanError(LoanError):
    """Raised when a member already holds an ACTIVE loan for the same book."""


class LoanNotFoundError(LoanError):
    """Raised when a loan record cannot be found."""


class LoanForbiddenError(LoanError):
    """Raised when a non-owner non-admin attempts to access or return a loan."""


class LoanAlreadyReturnedError(LoanError):
    """Raised when returning a loan that is already in a closed/returned state."""


class LoanService:
    """Coordinates atomic borrowing, due-date tracking, fine calculation, and returns."""

    def __init__(
        self,
        book_repo: BookRepository,
        loan_repo: LoanRepository,
        fine_policy: FinePolicy | None = None,
        loan_days: int = 14,
    ) -> None:
        if loan_days <= 0:
            raise ValueError("loan_days must be positive")
        self.book_repo = book_repo
        self.loan_repo = loan_repo
        self.fine_policy: FinePolicy = fine_policy or StandardDailyFinePolicy()
        self.loan_days = loan_days

    def borrow_book(
        self,
        user_id: int,
        book_id: int,
        now: datetime | None = None,
    ) -> dict[str, object]:
        book = self.book_repo.get_by_id_for_update(book_id)
        if book is None:
            raise LoanBookNotFoundError("Book not found")

        existing_active = self.loan_repo.get_active_loan_for_user_and_book(
            user_id=user_id,
            book_id=book_id,
        )
        if existing_active is not None:
            raise DuplicateActiveLoanError(
                "Member already has an active loan for this book"
            )

        available = (
            book["available_copies"] if isinstance(book, dict) else book.available_copies
        )
        if available <= 0:
            raise BookUnavailableError("No available copies for this book")

        current_time = now or datetime.now(timezone.utc)
        due_date = current_time + timedelta(days=self.loan_days)

        if isinstance(book, dict):
            book["available_copies"] = available - 1
        else:
            book.available_copies = available - 1
        self.book_repo.save(book)

        loan_record = {
            "user_id": user_id,
            "book_id": book_id,
            "borrowed_at": current_time,
            "due_date": due_date,
            "returned_at": None,
            "status": "ACTIVE",
            "fine_amount": Decimal("0.00"),
        }
        saved_loan = self.loan_repo.save(loan_record)
        return saved_loan if isinstance(saved_loan, dict) else loan_record

    def return_book(
        self,
        loan_id: int,
        actor_user_id: int,
        actor_role: str,
        now: datetime | None = None,
    ) -> dict[str, object]:
        loan = self.loan_repo.get_by_id_for_update(loan_id)
        if loan is None:
            raise LoanNotFoundError("Loan not found")

        loan_user_id = loan["user_id"] if isinstance(loan, dict) else loan.user_id
        if actor_role != "ADMIN" and loan_user_id != actor_user_id:
            raise LoanForbiddenError("Not allowed to return another user's loan")

        status = loan["status"] if isinstance(loan, dict) else loan.status
        if status in {"RETURNED", "RETURNED_LATE"}:
            raise LoanAlreadyReturnedError("Loan has already been returned")

        book_id = loan["book_id"] if isinstance(loan, dict) else loan.book_id
        book = self.book_repo.get_by_id_for_update(book_id)
        if book is None:
            raise LoanBookNotFoundError("Associated book not found")

        return_time = now or datetime.now(timezone.utc)
        due_date = loan["due_date"] if isinstance(loan, dict) else loan.due_date
        is_late = return_time > due_date
        new_status = "RETURNED_LATE" if is_late else "RETURNED"
        fine = (
            self.fine_policy.calculate_fine(due_date, return_time)
            if is_late
            else Decimal("0.00")
        )

        current_available = (
            book["available_copies"] if isinstance(book, dict) else book.available_copies
        )
        if isinstance(book, dict):
            book["available_copies"] = current_available + 1
        else:
            book.available_copies = current_available + 1
        self.book_repo.save(book)

        if isinstance(loan, dict):
            loan["returned_at"] = return_time
            loan["status"] = new_status
            loan["fine_amount"] = fine
            saved_loan = self.loan_repo.save(loan)
            return saved_loan if isinstance(saved_loan, dict) else loan

        loan.returned_at = return_time
        loan.status = new_status
        self.loan_repo.save(loan)
        return {
            "id": loan.id,
            "user_id": loan.user_id,
            "book_id": loan.book_id,
            "borrowed_at": loan.borrowed_at,
            "due_date": loan.due_date,
            "returned_at": loan.returned_at,
            "status": loan.status,
            "fine_amount": fine,
        }

    def list_member_loans(
        self,
        user_id: int,
        now: datetime | None = None,
    ) -> list[dict[str, object]]:
        current_time = now or datetime.now(timezone.utc)
        loans = self.loan_repo.list_by_user(user_id)
        results: list[dict[str, object]] = []

        for item in loans:
            data = (
                dict(item)
                if isinstance(item, dict)
                else {
                    "id": item.id,
                    "user_id": item.user_id,
                    "book_id": item.book_id,
                    "borrowed_at": item.borrowed_at,
                    "due_date": item.due_date,
                    "returned_at": item.returned_at,
                    "status": item.status,
                    "fine_amount": Decimal("0.00"),
                }
            )
            effective_status = data["status"]
            if effective_status == "ACTIVE" and current_time > data["due_date"]:
                effective_status = "OVERDUE"
            data["status"] = effective_status
            data["is_overdue"] = (
                effective_status == "OVERDUE" or data["status"] == "RETURNED_LATE"
            )
            results.append(data)

        return results