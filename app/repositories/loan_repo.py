from typing import Protocol


class LoanRepository(Protocol):
    """Repository contract for loan persistence, active loan checks, and user loan history."""

    def get_by_id(self, loan_id: int) -> object | None:
        ...

    def get_by_id_for_update(self, loan_id: int) -> object | None:
        ...

    def get_active_loan_for_user_and_book(
        self,
        user_id: int,
        book_id: int,
    ) -> object | None:
        ...

    def list_by_user(self, user_id: int) -> list[object]:
        ...

    def save(self, loan: object) -> object:
        ...