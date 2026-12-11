class BookInventory:
    """Encapsulates book copy counts and domain stock invariants."""

    def __init__(
        self,
        book_id: int,
        isbn: str,
        title: str,
        total_copies: int,
        available_copies: int,
    ) -> None:
        if total_copies <= 0:
            raise ValueError("Total copies must be positive")
        if not (0 <= available_copies <= total_copies):
            raise ValueError("Available copies out of valid bounds")

        self.id = book_id
        self.isbn = isbn
        self.title = title
        self._total_copies = total_copies
        self._available_copies = available_copies

    @property
    def total_copies(self) -> int:
        return self._total_copies

    @property
    def available_copies(self) -> int:
        return self._available_copies

    def checkout_copy(self) -> None:
        if self._available_copies <= 0:
            raise ValueError("No copies available for lending")
        self._available_copies -= 1

    def return_copy(self) -> None:
        if self._available_copies >= self._total_copies:
            raise ValueError("Cannot exceed total catalog copies")
        self._available_copies += 1