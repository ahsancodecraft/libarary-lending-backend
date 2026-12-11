from datetime import datetime, timedelta, timezone

from app.domain.inventory import BookInventory


class LoanRecord:
    """Manages loan lifecycle states, 14-day due date, and return transitions."""

    def __init__(
        self,
        loan_id: int,
        user_id: int,
        book_id: int,
        days: int = 14,
        borrowed_at: datetime | None = None,
    ) -> None:
        if days <= 0:
            raise ValueError("Loan period days must be positive")

        self.id = loan_id
        self.user_id = user_id
        self.book_id = book_id
        self.borrowed_at = borrowed_at or datetime.now(timezone.utc)
        self.due_date = self.borrowed_at + timedelta(days=days)
        self.returned_at: datetime | None = None
        self.status = "ACTIVE"

    def is_overdue(self, as_of: datetime | None = None) -> bool:
        current_time = as_of or datetime.now(timezone.utc)
        return self.status in {"ACTIVE", "OVERDUE"} and current_time > self.due_date

    def mark_returned(
        self,
        inventory: BookInventory,
        returned_at: datetime | None = None,
    ) -> None:
        if self.status not in {"ACTIVE", "OVERDUE"}:
            raise ValueError("Loan has already been returned")

        now = returned_at or datetime.now(timezone.utc)
        self.returned_at = now
        self.status = "RETURNED_LATE" if now > self.due_date else "RETURNED"
        inventory.return_copy()