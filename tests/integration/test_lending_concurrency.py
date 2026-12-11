from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import threading

from app.api.v1.deps import (
    InMemoryCatalogStore,
    StoreBookRepository,
    StoreLoanRepository,
)
from app.services.book_service import BookService
from app.services.loan_service import (
    BookUnavailableError,
    DuplicateActiveLoanError,
    LoanAlreadyReturnedError,
    LoanService,
)


class ThreadSafeBookRepo(StoreBookRepository):
    def __init__(self, store: InMemoryCatalogStore, lock: threading.Lock) -> None:
        super().__init__(store)
        self._lock = lock

    def get_by_id_for_update(self, book_id: int) -> dict[str, object] | None:
        return self.store.books.get(book_id)


def test_last_copy_concurrent_borrow_allows_only_one_winner() -> None:
    store = InMemoryCatalogStore()
    tx_lock = threading.Lock()
    book_repo = ThreadSafeBookRepo(store, tx_lock)
    loan_repo = StoreLoanRepository(store)
    book_service = BookService(book_repo)
    loan_service = LoanService(book_repo, loan_repo)

    book = book_service.create_book(
        category_id=1,
        isbn="978-0132350884",
        title="Clean Code",
        author="Robert C. Martin",
        total_copies=1,
    )
    book_id = int(book["id"])

    def attempt_borrow(member_id: int) -> str:
        with tx_lock:
            try:
                loan_service.borrow_book(user_id=member_id, book_id=book_id)
                return "201_CREATED"
            except BookUnavailableError:
                return "409_CONFLICT"

    with ThreadPoolExecutor(max_workers=5) as executor:
        outcomes = list(executor.map(attempt_borrow, [101, 102, 103, 104, 105]))

    assert outcomes.count("201_CREATED") == 1
    assert outcomes.count("409_CONFLICT") == 4
    assert book["available_copies"] == 0


def test_same_member_concurrent_borrow_blocks_duplicate_active_loan() -> None:
    store = InMemoryCatalogStore()
    tx_lock = threading.Lock()
    book_repo = ThreadSafeBookRepo(store, tx_lock)
    loan_repo = StoreLoanRepository(store)
    book_service = BookService(book_repo)
    loan_service = LoanService(book_repo, loan_repo)

    book = book_service.create_book(
        category_id=1,
        isbn="978-0201616224",
        title="The Pragmatic Programmer",
        author="Andrew Hunt",
        total_copies=3,
    )
    book_id = int(book["id"])

    def attempt_same_member_borrow(_: int) -> str:
        with tx_lock:
            try:
                loan_service.borrow_book(user_id=501, book_id=book_id)
                return "201_CREATED"
            except DuplicateActiveLoanError:
                return "409_CONFLICT"

    with ThreadPoolExecutor(max_workers=4) as executor:
        outcomes = list(executor.map(attempt_same_member_borrow, range(4)))

    assert outcomes.count("201_CREATED") == 1
    assert outcomes.count("409_CONFLICT") == 3
    assert book["available_copies"] == 2


def test_concurrent_double_return_restores_stock_once() -> None:
    store = InMemoryCatalogStore()
    tx_lock = threading.Lock()
    book_repo = ThreadSafeBookRepo(store, tx_lock)
    loan_repo = StoreLoanRepository(store)
    book_service = BookService(book_repo)
    loan_service = LoanService(book_repo, loan_repo)

    book = book_service.create_book(
        category_id=1,
        isbn="978-0134494166",
        title="Clean Architecture",
        author="Robert C. Martin",
        total_copies=1,
    )
    loan = loan_service.borrow_book(user_id=601, book_id=int(book["id"]))
    loan_id = int(loan["id"])
    assert book["available_copies"] == 0

    def attempt_return(_: int) -> str:
        with tx_lock:
            try:
                loan_service.return_book(
                    loan_id=loan_id,
                    actor_user_id=601,
                    actor_role="MEMBER",
                )
                return "200_OK"
            except LoanAlreadyReturnedError:
                return "400_BAD_REQUEST"

    with ThreadPoolExecutor(max_workers=4) as executor:
        outcomes = list(executor.map(attempt_return, range(4)))

    assert outcomes.count("200_OK") == 1
    assert outcomes.count("400_BAD_REQUEST") == 3
    assert book["available_copies"] == 1


def test_member_loan_history_computes_overdue_status() -> None:
    store = InMemoryCatalogStore()
    book_repo = StoreBookRepository(store)
    loan_repo = StoreLoanRepository(store)
    book_service = BookService(book_repo)
    loan_service = LoanService(book_repo, loan_repo)

    book = book_service.create_book(
        category_id=1,
        isbn="978-1491950357",
        title="Designing Data-Intensive Applications",
        author="Martin Kleppmann",
        total_copies=2,
    )
    borrowed_at = datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc)
    loan_service.borrow_book(user_id=701, book_id=int(book["id"]), now=borrowed_at)

    after_due = borrowed_at + timedelta(days=15)
    history = loan_service.list_member_loans(user_id=701, now=after_due)

    assert len(history) == 1
    assert history[0]["status"] == "OVERDUE"
    assert history[0]["is_overdue"] is True