from app.repositories.book_repo import BookRepository


class BookError(Exception):
    """Base domain-service error for book catalog and inventory operations."""


class BookNotFoundError(BookError):
    """Raised when a requested book record does not exist."""


class DuplicateIsbnError(BookError):
    """Raised when attempting to create a book with an existing ISBN."""


class InvalidInventoryError(BookError):
    """Raised when book copy counts or inventory adjustments violate invariants."""


class BookHasActiveLoansError(BookError):
    """Raised when deleting a book that still has active loans."""


class BookService:
    """Orchestrates catalog creation, search/filtering, inventory updates, and deletion."""

    def __init__(self, book_repo: BookRepository) -> None:
        self.book_repo = book_repo

    def create_book(
        self,
        category_id: int,
        isbn: str,
        title: str,
        author: str,
        total_copies: int,
    ) -> object:
        if total_copies <= 0:
            raise InvalidInventoryError("total_copies must be positive")
        if self.book_repo.get_by_isbn(isbn) is not None:
            raise DuplicateIsbnError("A book with this ISBN already exists")

        book_data = {
            "category_id": category_id,
            "isbn": isbn,
            "title": title,
            "author": author,
            "total_copies": total_copies,
            "available_copies": total_copies,
        }
        return self.book_repo.save(book_data)

    def list_books(
        self,
        title: str | None = None,
        author: str | None = None,
        available_only: bool = False,
    ) -> list[object]:
        return self.book_repo.list_books(
            title=title,
            author=author,
            available_only=available_only,
        )

    def update_copies(self, book_id: int, new_total_copies: int) -> object:
        if new_total_copies <= 0:
            raise InvalidInventoryError("total_copies must be positive")

        book = self.book_repo.get_by_id_for_update(book_id)
        if book is None:
            raise BookNotFoundError("Book not found")

        current_total = getattr(book, "total_copies", book["total_copies"]) if isinstance(book, dict) else book.total_copies
        current_available = (
            getattr(book, "available_copies", book["available_copies"])
            if isinstance(book, dict)
            else book.available_copies
        )
        borrowed_copies = current_total - current_available

        if new_total_copies < borrowed_copies:
            raise InvalidInventoryError(
                "New total_copies cannot be less than currently borrowed copies"
            )

        new_available = new_total_copies - borrowed_copies
        if not (0 <= new_available <= new_total_copies):
            raise InvalidInventoryError("available_copies out of valid bounds")

        if isinstance(book, dict):
            book["total_copies"] = new_total_copies
            book["available_copies"] = new_available
        else:
            book.total_copies = new_total_copies
            book.available_copies = new_available

        return self.book_repo.save(book)

    def delete_book(self, book_id: int) -> None:
        book = self.book_repo.get_by_id(book_id)
        if book is None:
            raise BookNotFoundError("Book not found")

        active_loans = self.book_repo.count_active_loans(book_id)
        if active_loans > 0:
            raise BookHasActiveLoansError("Cannot delete a book with active loans")

        self.book_repo.delete(book)