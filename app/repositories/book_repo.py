from typing import Protocol


class BookRepository(Protocol):
    """Repository contract for book catalog persistence and row-locked lookup."""

    def get_by_id(self, book_id: int) -> object | None:
        ...

    def get_by_id_for_update(self, book_id: int) -> object | None:
        ...

    def get_by_isbn(self, isbn: str) -> object | None:
        ...

    def list_books(
        self,
        title: str | None = None,
        author: str | None = None,
        available_only: bool = False,
    ) -> list[object]:
        ...

    def save(self, book: object) -> object:
        ...

    def delete(self, book: object) -> None:
        ...

    def count_active_loans(self, book_id: int) -> int:
        ...