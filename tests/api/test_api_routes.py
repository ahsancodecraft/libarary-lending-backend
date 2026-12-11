from fastapi.testclient import TestClient
import pytest

from app.api.v1.deps import get_store
from app.core.security import create_access_token
from app.main import app


@pytest.fixture(autouse=True)
def reset_store() -> None:
    store = get_store()
    store.users.clear()
    store.categories.clear()
    store.books.clear()
    store.loans.clear()
    store.active_loans_by_book.clear()
    store._user_id = 1
    store._cat_id = 1
    store._book_id = 1
    store._loan_id = 1


def _auth_header(user_id: int, role: str) -> dict[str, str]:
    token = create_access_token(subject=user_id, role=role)
    return {"Authorization": f"Bearer {token}"}


def test_register_login_and_catalog_admin_guard() -> None:
    client = TestClient(app)

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok"}

    admin_reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "librarian@library.com",
            "password": "StrongPassword123",
            "full_name": "Chief Librarian",
            "role": "ADMIN",
        },
    )
    assert admin_reg.status_code == 201
    assert "password_hash" not in admin_reg.json()

    member_reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "member@library.com",
            "password": "StrongPassword123",
            "full_name": "Member User",
            "role": "MEMBER",
        },
    )
    assert member_reg.status_code == 201

    member_login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "member@library.com",
            "password": "StrongPassword123",
        },
    )
    assert member_login.status_code == 200
    member_token = member_login.json()["access_token"]

    admin_login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "librarian@library.com",
            "password": "StrongPassword123",
        },
    )
    assert admin_login.status_code == 200
    admin_token = admin_login.json()["access_token"]

    forbidden = client.post(
        "/api/v1/books",
        headers={"Authorization": f"Bearer {member_token}"},
        json={
            "category_id": 1,
            "isbn": "978-0132350884",
            "title": "Clean Code",
            "author": "Robert C. Martin",
            "total_copies": 2,
        },
    )
    assert forbidden.status_code == 403

    created = client.post(
        "/api/v1/books",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "category_id": 1,
            "isbn": "978-0132350884",
            "title": "Clean Code",
            "author": "Robert C. Martin",
            "total_copies": 2,
        },
    )
    assert created.status_code == 201
    assert created.json()["available_copies"] == 2


def test_duplicate_email_and_invalid_login_return_expected_errors() -> None:
    client = TestClient(app)
    payload = {
        "email": "duplicate@library.com",
        "password": "StrongPassword123",
        "full_name": "Reader One",
        "role": "MEMBER",
    }
    first = client.post("/api/v1/auth/register", json=payload)
    assert first.status_code == 201

    duplicate = client.post("/api/v1/auth/register", json=payload)
    assert duplicate.status_code == 409

    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "duplicate@library.com", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401


def test_category_creation_and_duplicate_isbn_conflict() -> None:
    client = TestClient(app)
    admin_headers = _auth_header(user_id=1, role="ADMIN")
    member_headers = _auth_header(user_id=2, role="MEMBER")

    cat_forbidden = client.post(
        "/api/v1/categories",
        headers=member_headers,
        json={"name": "Software Engineering", "description": "CS books"},
    )
    assert cat_forbidden.status_code == 403

    cat_created = client.post(
        "/api/v1/categories",
        headers=admin_headers,
        json={"name": "Software Engineering", "description": "CS books"},
    )
    assert cat_created.status_code == 201
    cat_id = cat_created.json()["id"]

    cat_dup = client.post(
        "/api/v1/categories",
        headers=admin_headers,
        json={"name": "Software Engineering", "description": "Duplicate"},
    )
    assert cat_dup.status_code == 409

    book_payload = {
        "category_id": cat_id,
        "isbn": "978-0132350884",
        "title": "Clean Code",
        "author": "Robert C. Martin",
        "total_copies": 3,
    }
    assert client.post("/api/v1/books", headers=admin_headers, json=book_payload).status_code == 201
    assert client.post("/api/v1/books", headers=admin_headers, json=book_payload).status_code == 409


def test_public_book_search_and_availability_filter() -> None:
    client = TestClient(app)
    admin_headers = _auth_header(user_id=1, role="ADMIN")
    member_headers = _auth_header(user_id=3, role="MEMBER")

    b1 = client.post(
        "/api/v1/books",
        headers=admin_headers,
        json={
            "category_id": 1,
            "isbn": "978-0132350884",
            "title": "Clean Code",
            "author": "Robert Martin",
            "total_copies": 1,
        },
    ).json()
    client.post(
        "/api/v1/books",
        headers=admin_headers,
        json={
            "category_id": 1,
            "isbn": "978-1491950357",
            "title": "Designing Data-Intensive Applications",
            "author": "Martin Kleppmann",
            "total_copies": 2,
        },
    )

    client.post(
        "/api/v1/loans/borrow",
        headers=member_headers,
        json={"book_id": b1["id"]},
    )

    by_title = client.get("/api/v1/books", params={"title": "Designing"})
    assert by_title.status_code == 200
    assert len(by_title.json()) == 1

    only_available = client.get("/api/v1/books", params={"available_only": True})
    assert only_available.status_code == 200
    assert len(only_available.json()) == 1
    assert only_available.json()[0]["isbn"] == "978-1491950357"


def test_patch_book_rejects_reducing_total_below_borrowed() -> None:
    client = TestClient(app)
    admin_headers = _auth_header(user_id=1, role="ADMIN")
    member1 = _auth_header(user_id=10, role="MEMBER")
    member2 = _auth_header(user_id=11, role="MEMBER")

    book = client.post(
        "/api/v1/books",
        headers=admin_headers,
        json={
            "category_id": 1,
            "isbn": "978-0201616224",
            "title": "The Pragmatic Programmer",
            "author": "Andrew Hunt",
            "total_copies": 3,
        },
    ).json()
    book_id = book["id"]

    assert client.post("/api/v1/loans/borrow", headers=member1, json={"book_id": book_id}).status_code == 201
    assert client.post("/api/v1/loans/borrow", headers=member2, json={"book_id": book_id}).status_code == 201

    invalid_patch = client.patch(
        f"/api/v1/books/{book_id}",
        headers=admin_headers,
        json={"total_copies": 1},
    )
    assert invalid_patch.status_code == 400

    valid_patch = client.patch(
        f"/api/v1/books/{book_id}",
        headers=admin_headers,
        json={"total_copies": 4},
    )
    assert valid_patch.status_code == 200
    assert valid_patch.json()["total_copies"] == 4
    assert valid_patch.json()["available_copies"] == 2


def test_borrow_zero_stock_duplicate_borrow_and_other_user_return_forbidden() -> None:
    client = TestClient(app)
    admin_headers = _auth_header(user_id=1, role="ADMIN")
    member_a = _auth_header(user_id=21, role="MEMBER")
    member_b = _auth_header(user_id=22, role="MEMBER")

    book = client.post(
        "/api/v1/books",
        headers=admin_headers,
        json={
            "category_id": 1,
            "isbn": "978-0134494166",
            "title": "Clean Architecture",
            "author": "Robert C. Martin",
            "total_copies": 1,
        },
    ).json()
    book_id = book["id"]

    first_borrow = client.post(
        "/api/v1/loans/borrow",
        headers=member_a,
        json={"book_id": book_id},
    )
    assert first_borrow.status_code == 201
    loan_id = first_borrow.json()["id"]

    duplicate_borrow = client.post(
        "/api/v1/loans/borrow",
        headers=member_a,
        json={"book_id": book_id},
    )
    assert duplicate_borrow.status_code == 409

    zero_stock_borrow = client.post(
        "/api/v1/loans/borrow",
        headers=member_b,
        json={"book_id": book_id},
    )
    assert zero_stock_borrow.status_code == 409

    other_user_return = client.post(
        f"/api/v1/loans/{loan_id}/return",
        headers=member_b,
    )
    assert other_user_return.status_code == 403

    my_loans = client.get("/api/v1/loans/me", headers=member_a)
    assert my_loans.status_code == 200
    assert len(my_loans.json()) == 1
    assert my_loans.json()[0]["id"] == loan_id


def test_borrow_duplicate_return_and_delete_conflict() -> None:
    client = TestClient(app)
    admin_headers = _auth_header(user_id=1, role="ADMIN")
    member_headers = _auth_header(user_id=5, role="MEMBER")

    book = client.post(
        "/api/v1/books",
        headers=admin_headers,
        json={
            "category_id": 1,
            "isbn": "978-0321125217",
            "title": "Domain-Driven Design",
            "author": "Eric Evans",
            "total_copies": 1,
        },
    ).json()
    book_id = book["id"]

    borrow_res = client.post(
        "/api/v1/loans/borrow",
        headers=member_headers,
        json={"book_id": book_id},
    )
    assert borrow_res.status_code == 201
    loan_id = borrow_res.json()["id"]

    delete_active = client.delete(
        f"/api/v1/books/{book_id}",
        headers=admin_headers,
    )
    assert delete_active.status_code == 409

    first_return = client.post(
        f"/api/v1/loans/{loan_id}/return",
        headers=member_headers,
    )
    assert first_return.status_code == 200
    assert first_return.json()["status"] == "RETURNED"

    second_return = client.post(
        f"/api/v1/loans/{loan_id}/return",
        headers=member_headers,
    )
    assert second_return.status_code == 400

    delete_after_return = client.delete(
        f"/api/v1/books/{book_id}",
        headers=admin_headers,
    )
    assert delete_after_return.status_code == 204