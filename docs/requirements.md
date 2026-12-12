# Requirements Specification — Library Book Lending Backend API

## 1. Purpose & Scope

This document defines the functional, data, security, testing, and deployment requirements for the **Library Book Lending Backend API** built with **FastAPI**, **SQLAlchemy**, **PostgreSQL 16**, **Pydantic v2**, and **Alembic**.

The system supports:
- User registration and JWT-based authentication with role-based access control (`ADMIN` and `MEMBER`).
- Library catalog and category management with search/availability filtering.
- Atomic book borrowing, due-date and overdue tracking, idempotent book returns, and stock-safe updates/deletions.
- Automated testing (`pytest`), continuous integration (GitHub Actions), containerized execution (Docker / Docker Compose), and cloud hosting on Render.

---

## 2. User Roles & Permissions (RBAC)

| Role | Capabilities | Restrictions |
| :--- | :--- | :--- |
| **ADMIN** | Register/login; create categories; create, update (`PATCH`), and delete (`DELETE`) books; view and return loans | Cannot lower `total_copies` below active borrowed copies; cannot delete a book that has active loans |
| **MEMBER** | Register/login; browse and search books; borrow available books; view personal loan history (`/api/v1/loans/me`); return own active loans | Cannot create/edit/delete books or create categories (`403 Forbidden`); cannot borrow the same book twice while a loan is active (`409 Conflict`); cannot return another user's loan (`403 Forbidden`) |

---

## 3. Core Entities & Data Rules

### 3.1 Users
- `id` (primary key), `email` (unique, normalized lowercase), `password_hash` (`bcrypt`), `full_name`, `role` (`ADMIN` or `MEMBER`), `created_at` (UTC).
- Duplicate email registration returns `409 Conflict`.
- Invalid credentials return `401 Unauthorized`.

### 3.2 Categories & Books
- **Categories:** `id`, `name` (unique), `description`. Duplicate category names return `409 Conflict`.
- **Books:** `id`, `category_id`, `isbn` (unique), `title`, `author`, `total_copies` (greater than or equal to 0), `available_copies` (greater than or equal to 0 and less than or equal to `total_copies`).
- Duplicate ISBN creation returns `409 Conflict`.
- Updating `total_copies` below currently checked-out copies (`total_copies - available_copies`) returns `400 Bad Request`.
- Deleting a book with active (`ACTIVE` / `OVERDUE`) loans returns `409 Conflict`.

### 3.3 Loans & Lifecycle
- **Borrowing (`POST /api/v1/loans/borrow`):**
  - Requires `available_copies > 0`; otherwise returns `409 Conflict`.
  - Rejects duplicate active loan for the same `(user_id, book_id)` pair with `409 Conflict`.
  - Decrements `available_copies` by `1` and creates a loan with `status = ACTIVE`, `borrowed_at`, and `due_at`.
- **Overdue Status (`GET /api/v1/loans/me`):**
  - Active loans whose current time exceeds `due_at` are reported as `OVERDUE` (`is_overdue = true`).
- **Returning (`POST /api/v1/loans/{loan_id}/return`):**
  - Only the loan owner or an `ADMIN` can return the loan (`403 Forbidden` otherwise).
  - Returning an already returned loan returns `400 Bad Request`.
  - Marks `status = RETURNED`, sets `returned_at`, and increments `available_copies` by `1` once.

---

## 4. API Contract Summary

- `GET /health` -> Service health status (`200 OK`, `{"status": "ok"}`).
- `POST /api/v1/auth/register` -> Register user (`201 Created`).
- `POST /api/v1/auth/login` -> Issue JWT bearer token (`200 OK`).
- `GET /api/v1/books` -> List/search books with optional filters (`200 OK`).
- `POST /api/v1/books` -> Create book (`201 Created`, `ADMIN`).
- `PATCH /api/v1/books/{book_id}` -> Update book (`200 OK`, `ADMIN`).
- `DELETE /api/v1/books/{book_id}` -> Delete book (`204 No Content`, `ADMIN`).
- `POST /api/v1/categories` -> Create category (`201 Created`, `ADMIN`).
- `POST /api/v1/loans/borrow` -> Borrow book (`201 Created`, authenticated).
- `GET /api/v1/loans/me` -> List current user's loans (`200 OK`, authenticated).
- `POST /api/v1/loans/{loan_id}/return` -> Return borrowed book (`200 OK`, owner or `ADMIN`).

---

## 5. Testing, CI/CD & Deployment Requirements

- **Automated Tests (`pytest -v`):** Must cover unit tests (domain models, fine/overdue policies, services), API route/RBAC/error tests, and multi-threaded concurrency tests (last-copy contention, duplicate active borrow prevention, double-return idempotency).
- **CI Pipeline (`.github/workflows/ci.yml`):** Must run on `push` and `pull_request` using PostgreSQL 16, execute `alembic upgrade head`, and run the full `pytest` suite.
- **Containerization & Cloud:** `Dockerfile`, `docker-compose.yml`, and `requirements.txt` must support local container startup and cloud deployment on Render (`https://libarary-lending-api.onrender.com`).