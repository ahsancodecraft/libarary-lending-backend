from dataclasses import dataclass
from typing import Any

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.models import User
from app.db.session import get_db
from app.services.book_service import BookService
from app.services.loan_service import LoanService

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class CurrentUser:
    id: int
    email: str
    role: str


class InMemoryCatalogStore:
    def __init__(self) -> None:
        self.users: dict[int, dict[str, Any]] = {}
        self.categories: dict[int, dict[str, Any]] = {}
        self.books: dict[int, dict[str, Any]] = {}
        self.loans: dict[int, dict[str, Any]] = {}
        self.active_loans_by_book: dict[int, int] = {}
        self._user_id = 1
        self._cat_id = 1
        self._book_id = 1
        self._loan_id = 1


_STORE = InMemoryCatalogStore()


class StoreBookRepository:
    def __init__(self, store: InMemoryCatalogStore) -> None:
        self.store = store

    def get_by_id(self, book_id: int) -> dict[str, Any] | None:
        return self.store.books.get(book_id)

    def get_by_id_for_update(self, book_id: int) -> dict[str, Any] | None:
        return self.store.books.get(book_id)

    def get_by_isbn(self, isbn: str) -> dict[str, Any] | None:
        for book in self.store.books.values():
            if book["isbn"] == isbn:
                return book
        return None

    def list_books(
        self,
        title: str | None = None,
        author: str | None = None,
        available_only: bool = False,
    ) -> list[dict[str, Any]]:
        books = list(self.store.books.values())
        if title:
            books = [b for b in books if title.lower() in str(b["title"]).lower()]
        if author:
            books = [b for b in books if author.lower() in str(b["author"]).lower()]
        if available_only:
            books = [b for b in books if int(b["available_copies"]) > 0]
        return books

    def save(self, book: dict[str, Any]) -> dict[str, Any]:
        if "id" not in book or book["id"] is None:
            book["id"] = self.store._book_id
            self.store._book_id += 1
        self.store.books[int(book["id"])] = book
        return book

    def delete(self, book: dict[str, Any]) -> None:
        self.store.books.pop(int(book["id"]), None)

    def count_active_loans(self, book_id: int) -> int:
        return self.store.active_loans_by_book.get(book_id, 0)


class StoreLoanRepository:
    def __init__(self, store: InMemoryCatalogStore) -> None:
        self.store = store

    def get_by_id(self, loan_id: int) -> dict[str, Any] | None:
        return self.store.loans.get(loan_id)

    def get_by_id_for_update(self, loan_id: int) -> dict[str, Any] | None:
        return self.store.loans.get(loan_id)

    def get_active_loan_for_user_and_book(
        self,
        user_id: int,
        book_id: int,
    ) -> dict[str, Any] | None:
        for loan in self.store.loans.values():
            if (
                int(loan["user_id"]) == user_id
                and int(loan["book_id"]) == book_id
                and loan["status"] in {"ACTIVE", "OVERDUE"}
            ):
                return loan
        return None

    def list_by_user(self, user_id: int) -> list[dict[str, Any]]:
        return [
            loan
            for loan in self.store.loans.values()
            if int(loan["user_id"]) == user_id
        ]

    def save(self, loan: dict[str, Any]) -> dict[str, Any]:
        if "id" not in loan or loan["id"] is None:
            loan["id"] = self.store._loan_id
            self.store._loan_id += 1
        self.store.loans[int(loan["id"])] = loan

        book_id = int(loan["book_id"])
        active_count = sum(
            1
            for item in self.store.loans.values()
            if int(item["book_id"]) == book_id and item["status"] in {"ACTIVE", "OVERDUE"}
        )
        self.store.active_loans_by_book[book_id] = active_count
        return loan


def get_store() -> InMemoryCatalogStore:
    return _STORE


def get_book_service() -> BookService:
    return BookService(StoreBookRepository(_STORE))


def get_loan_service() -> LoanService:
    return LoanService(
        book_repo=StoreBookRepository(_STORE),
        loan_repo=StoreLoanRepository(_STORE),
    )


def _current_user_from_jwt_claims(claims: dict[str, Any], db: Session) -> CurrentUser:
    raw_sub = claims.get("sub")
    if not raw_sub or not str(raw_sub).isdigit():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token subject",
        )
    user_id = int(raw_sub)
    role = str(claims.get("role", "")).upper()
    if role not in {"ADMIN", "MEMBER"}:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid role claim in token",
        )

    try:
        db_user = db.get(User, user_id)
    except Exception:
        db_user = None

    if db_user is not None:
        return CurrentUser(
            id=int(db_user.id),
            email=str(db_user.email),
            role=str(db_user.role),
        )

    store_user = _STORE.users.get(user_id)
    if store_user is not None:
        return CurrentUser(
            id=int(store_user["id"]),
            email=str(store_user["email"]),
            role=str(store_user["role"]),
        )

    email = str(claims.get("email") or f"user{user_id}@library.local")
    return CurrentUser(id=user_id, email=email, role=role)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> CurrentUser:
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    if credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication scheme",
        )

    token = credentials.credentials.strip()
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Empty bearer token",
        )

    try:
        claims = decode_access_token(token)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc

    return _current_user_from_jwt_claims(claims=claims, db=db)


def require_admin(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    if current_user.role != "ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required",
        )
    return current_user