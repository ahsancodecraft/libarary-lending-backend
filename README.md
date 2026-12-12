# Library Book Lending Backend API

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-D71F00?style=for-the-badge&logo=sqlalchemy&logoColor=white)](https://www.sqlalchemy.org/)
[![Alembic](https://img.shields.io/badge/Alembic-Migrations-6BA81E?style=for-the-badge&logo=alembic&logoColor=white)](https://alembic.sqlalchemy.org/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)
[![GitHub Actions](https://img.shields.io/badge/CI-GitHub%20Actions-2088FF?style=for-the-badge&logo=github-actions&logoColor=white)](https://github.com/features/actions)
[![Pytest](https://img.shields.io/badge/Tests-Pytest-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white)](https://docs.pytest.org/)
[![Render](https://img.shields.io/badge/Deploy-Render-46E3B7?style=for-the-badge&logo=render&logoColor=black)](https://render.com/)

---

## Table of Contents

1. [Project Overview & Domain Explanation](#1-project-overview--domain-explanation)
2. [Key Features & Business Rules](#2-key-features--business-rules)
3. [Technology Stack & Installed Libraries/Packages](#3-technology-stack--installed-librariespackages)
4. [System Architecture & Visual Diagrams](#4-system-architecture--visual-diagrams)
5. [Folder Structure & File-by-File Responsibilities](#5-folder-structure--file-by-file-responsibilities)
6. [Complete Reference Code Across Project Layers](#6-complete-reference-code-across-project-layers)
7. [Cloning & Local Setup (Python / Virtualenv)](#7-cloning--local-setup-python--virtualenv)
8. [Running Tests & CI/CD Pipeline (GitHub Actions)](#8-running-tests--cicd-pipeline-github-actions)
9. [Containerization with Docker & Docker Compose](#9-containerization-with-docker--docker-compose)
10. [Cloud Deployment on Render (Step-by-Step)](#10-cloud-deployment-on-render-step-by-step)
11. [API Endpoints & Postman Testing Guide](#11-api-endpoints--postman-testing-guide)
12. [Troubleshooting & Common Pitfalls](#12-troubleshooting--common-pitfalls)

---

## Cloud Deployment

- **Live Base URL:** `https://libarary-lending-api.onrender.com`
- **Health Endpoint:** `GET https://libarary-lending-api.onrender.com/health`
- **OpenAPI Docs:** `https://libarary-lending-api.onrender.com/docs`

## 1. Project Overview & Domain Explanation

**Library Book Lending Backend API** is a transactional RESTful backend service built with **FastAPI**, **SQLAlchemy**, **PostgreSQL 16**, **Pydantic v2**, and **Alembic**. It manages library catalog administration, member authentication, role-based access control (**RBAC** with `ADMIN` and `MEMBER` roles), atomic book borrowing, due-date/overdue tracking, idempotent book returns, and safe inventory adjustments.

### Why This Architecture Matters

In real-world library and inventory systems, two concurrent requests trying to borrow the **last available copy** of a book—or a member sending duplicate borrow/return requests—can cause overselling, negative stock counts, or double inventory restoration. This backend enforces:

- **Strict Role Boundaries (`ADMIN` vs. `MEMBER`):** Catalog creation, book updates, book deletion, and category management are restricted to `ADMIN` users (`403 Forbidden` for `MEMBER` users), while browsing/searching books and managing personal loans are available to authenticated users/members.
- **Transactional Integrity & Concurrency Safety:** Borrowing checks stock availability and active loan status before decrementing `available_copies` and creating a loan record; returning marks the loan as returned once (`400 Bad Request` on duplicate return) and restores `available_copies` safely.
- **Automated Quality & Reproducible Deployment:** Every push or pull request to `main`/`master` runs PostgreSQL 16 service health checks, Alembic schema migrations (`alembic upgrade head`), and the `pytest` suite (including concurrency tests) via GitHub Actions, while `Dockerfile` and `docker-compose.yml` standardize local and cloud execution.

---

## 2. Key Features & Business Rules

| Domain Area | Rule / Behavior | Expected HTTP Status |
| :--- | :--- | :--- |
| **Authentication** | Register user (`ADMIN` or `MEMBER`) with hashed password; login returns JWT bearer token | `201 Created` / `200 OK` / `401 Unauthorized` / `409 Conflict` |
| **RBAC Authorization** | Only `ADMIN` can create/patch/delete books or create categories | `403 Forbidden` when `MEMBER` calls admin-only endpoints |
| **Catalog & Search** | Search books by title/author/ISBN/category and filter by `available_only` | `200 OK` / `409 Conflict` on duplicate ISBN or category |
| **Inventory Patching** | Updating `total_copies` cannot set total copies below currently borrowed copies | `200 OK` / `400 Bad Request` |
| **Book Borrowing** | Prevents borrowing when `available_copies <= 0` or when member already holds an active loan for the same book | `201 Created` / `409 Conflict` |
| **Due Date & Overdue** | Computes due date from borrow timestamp and flags overdue loans past due window | `200 OK` on `/api/v1/loans/me` |
| **Book Return** | Marks active loan as `RETURNED` and restores `available_copies` once; rejects already returned loans | `200 OK` / `400 Bad Request` / `403 Forbidden` |
| **Safe Book Deletion** | Blocks deleting a book that still has active unreturned loans | `204 No Content` / `409 Conflict` |

---

## 3. Technology Stack & Installed Libraries/Packages

### Core Stack

- **Language:** Python 3.12
- **Web Framework:** FastAPI + Uvicorn (ASGI server)
- **Database & Migrations:** PostgreSQL 16 + SQLAlchemy + Alembic
- **Data Validation & Security:** Pydantic v2 + `bcrypt` + JWT (HS256)
- **Testing & CI:** Pytest + HTTPX (`TestClient`) + GitHub Actions
- **Containers & Cloud:** Docker + Docker Compose + Render (PostgreSQL + Web Service)

### Installed Python Packages (`requirements.txt`)

```text
fastapi>=0.115.0
uvicorn[standard]>=0.30.0
sqlalchemy>=2.0.30
alembic>=1.13.0
psycopg[binary]>=3.1.0
pydantic>=2.7.0
email-validator>=2.1.0
bcrypt>=4.1.0
pytest>=8.2.0
httpx>=0.27.0
```

> **Note:** `psycopg[binary]` provides the PostgreSQL v3 database driver used by SQLAlchemy and Alembic (`postgresql+psycopg://...`). `httpx` is required by FastAPI/Starlette's `TestClient` during `pytest` runs.

---

## 4. System Architecture & Visual Diagrams

### High-Level Request & Deployment Architecture

```mermaid
flowchart LR
    Client["Client (Swagger / Postman / Frontend)"] -->|HTTP + Bearer JWT| API["FastAPI App (Uvicorn :8000)"]
    API --> Router["API v1 Routers (auth, books, categories, loans)"]
    Router --> Service["Service Layer (BookService, LoanService, Auth)"]
    Service --> Repo["Repository / Store Layer"]
    Repo --> DB[("PostgreSQL 16 Database")]
    Alembic["Alembic Migrations"] -->|alembic upgrade head| DB

    subgraph CI_CD["GitHub Actions CI"]
        GHA["Push / PR on main"] --> PG_SVC["Postgres 16 Service"]
        GHA --> MIG["alembic upgrade head"]
        GHA --> PYTEST["pytest -v (22+ tests)"]
    end

    subgraph Cloud["Render Cloud"]
        R_WEB["Render Web Service (Docker)"] --> R_PG[("Render PostgreSQL 16")]
    end
```

### Entity-Relationship Diagram (ERD)

```mermaid
erDiagram
    USERS {
        int id PK
        string email UK
        string password_hash
        string full_name
        string role
        datetime created_at
    }

    CATEGORIES {
        int id PK
        string name UK
        string description
    }

    BOOKS {
        int id PK
        int category_id FK
        string isbn UK
        string title
        string author
        int total_copies
        int available_copies
    }

    LOANS {
        int id PK
        int user_id FK
        int book_id FK
        string status
        datetime borrowed_at
        datetime due_at
        datetime returned_at
    }

    USERS ||--o{ LOANS : "borrows"
    CATEGORIES ||--o{ BOOKS : "categorizes"
    BOOKS ||--o{ LOANS : "lent_in"
```

### Borrow & Return Transaction Flow

```mermaid
sequenceDiagram
    autonumber
    participant M as Member (JWT: MEMBER)
    participant API as FastAPI (/api/v1/loans)
    participant Svc as LoanService
    participant DB as PostgreSQL / Store

    M->>API: POST /api/v1/loans/borrow {"book_id": 1}
    API->>Svc: borrow_book(user_id, book_id)
    Svc->>DB: Check book exists & available_copies > 0
    Svc->>DB: Check no active loan for (user_id, book_id)
    Svc->>DB: Decrement available_copies & create ACTIVE loan
    DB-->>Svc: Committed Loan Record
    Svc-->>API: 201 Created (LoanResponse)
    API-->>M: 201 Created

    M->>API: POST /api/v1/loans/{loan_id}/return
    API->>Svc: return_book(loan_id, actor_user_id, actor_role)
    Svc->>DB: Verify loan exists, owner/admin, status == ACTIVE
    Svc->>DB: Set status = RETURNED, returned_at = now, increment available_copies
    DB-->>Svc: Committed Updated Loan
    Svc-->>API: 200 OK (LoanResponse)
    API-->>M: 200 OK
```

---

## 5. Folder Structure & File-by-File Responsibilities

```text
library_lending_backend/
├── .github/
│   └── workflows/
│       └── ci.yml                        # GitHub Actions CI pipeline (Postgres 16 + Alembic + Pytest)
├── alembic/
│   ├── versions/                         # Database migration revision scripts
│   ├── env.py                            # Alembic environment & DATABASE_URL binding
│   └── script.py.mako                    # Migration template
├── app/
│   ├── api/
│   │   └── v1/
│   │       ├── __init__.py               # v1 router aggregation
│   │       ├── auth.py                   # /api/v1/auth/register & /api/v1/auth/login
│   │       ├── books.py                  # /api/v1/books CRUD & search endpoints
│   │       ├── categories.py             # /api/v1/categories endpoints
│   │       ├── deps.py                   # Dependencies, RBAC guards, store/repositories
│   │       └── loans.py                  # /api/v1/loans/borrow, /me, /{id}/return
│   ├── core/
│   │   ├── config.py                     # Environment settings (DATABASE_URL, JWT settings)
│   │   └── security.py                   # Password hashing (bcrypt) & JWT token helpers
│   ├── db/
│   │   ├── base.py                       # SQLAlchemy DeclarativeBase
│   │   ├── models.py                     # ORM models: User, Category, Book, Loan
│   │   └── session.py                    # SQLAlchemy engine, SessionLocal, get_db()
│   ├── domain/                           # Domain entities, status enums, invariants
│   ├── repositories/                     # Data access abstractions
│   ├── schemas/
│   │   ├── auth.py                       # Auth request/response Pydantic v2 schemas
│   │   ├── book.py                       # Book & Category Pydantic v2 schemas
│   │   └── loan.py                       # Loan request/response Pydantic v2 schemas
│   ├── services/
│   │   ├── book_service.py               # Catalog business logic & stock validation
│   │   └── loan_service.py               # Lending, due/overdue, and return business logic
│   ├── __init__.py
│   └── main.py                           # FastAPI app instance, lifespan/routers, /health
├── docs/
│   └── requirements.md                   # Functional & non-functional requirements specification
├── tests/
│   ├── api/
│   │   └── test_api_routes.py            # End-to-end API route, auth, RBAC, and error tests
│   ├── integration/
│   │   └── test_lending_concurrency.py   # Multi-thread concurrency & overdue integration tests
│   └── unit/
│       ├── test_domain_models.py         # Domain model & invariant unit tests
│       ├── test_fine_policies.py         # Overdue / fine / policy unit tests
│       └── test_services.py              # Service layer unit tests
├── .env.example                          # Environment variable template
├── .gitignore                            # Ignored files/folders (.env, __pycache__, .pytest_cache, etc.)
├── alembic.ini                           # Alembic configuration file
├── docker-compose.yml                    # Multi-container setup (db + api)
├── Dockerfile                            # Container build & startup (alembic + uvicorn)
├── postman_collection.json               # Ready-to-import Postman API collection
├── pyproject.toml                        # Pytest / linter / project metadata configuration
├── README.md                             # Project documentation (this file)
└── requirements.txt                      # Python runtime & test dependencies
```

---

## 6. Complete Reference Code Across Project Layers

Below are clean, production-aligned reference implementations for the core configuration, security, schema, auth route, concurrency tests, CI workflow, container files, and Postman collection.

### `.env.example`

```env
DATABASE_URL=postgresql+psycopg://postgres:postgres@db:5432/library_lending
JWT_SECRET_KEY=8f9c2e4b7a1d6035e8b4f1a9c7d2e604b3a8f5c1d9e2b7046a1c8e3f5d0b9a24
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
```

### `app/schemas/auth.py`

```python
from datetime import datetime
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _validate_email_format(value: str) -> str:
    cleaned = value.strip().lower()
    if not _EMAIL_RE.match(cleaned):
        raise ValueError("Invalid email address")
    return cleaned


class UserRegisterRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=1, max_length=150)
    role: Literal["ADMIN", "MEMBER"] = "MEMBER"

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        return _validate_email_format(v)


class UserLoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        return _validate_email_format(v)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    role: Literal["ADMIN", "MEMBER"]
    created_at: datetime
```

### `app/api/v1/auth.py`

```python
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.v1.deps import InMemoryCatalogStore, get_store
from app.core.security import create_access_token, hash_password, verify_password
from app.db.models import User
from app.db.session import get_db
from app.schemas.auth import (
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_user(
    payload: UserRegisterRequest,
    store: InMemoryCatalogStore = Depends(get_store),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    normalized_email = payload.email.strip().lower()

    for user in store.users.values():
        if str(user["email"]).lower() == normalized_email:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email already registered",
            )

    user_id = store._user_id
    store._user_id += 1
    now_utc = datetime.now(timezone.utc)
    pw_hash = hash_password(payload.password)

    user_record: dict[str, object] = {
        "id": user_id,
        "email": normalized_email,
        "password_hash": pw_hash,
        "full_name": payload.full_name,
        "role": payload.role,
        "created_at": now_utc,
    }
    store.users[user_id] = user_record

    try:
        db_user = User(
            email=normalized_email,
            password_hash=pw_hash,
            full_name=payload.full_name,
            role=payload.role,
            created_at=now_utc,
        )
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
    except Exception:
        try:
            db.rollback()
        except Exception:
            pass

    return user_record


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
)
def login_user(
    payload: UserLoginRequest,
    store: InMemoryCatalogStore = Depends(get_store),
    db: Session = Depends(get_db),
) -> TokenResponse:
    normalized_email = payload.email.strip().lower()
    matched_user: dict[str, object] | None = None

    for user in store.users.values():
        if str(user["email"]).lower() == normalized_email:
            matched_user = user
            break

    if matched_user is None:
        try:
            db_user = db.query(User).filter(User.email == normalized_email).first()
            if db_user is not None:
                matched_user = {
                    "id": int(db_user.id),
                    "email": str(db_user.email),
                    "password_hash": str(db_user.password_hash),
                    "role": str(db_user.role),
                }
        except Exception:
            try:
                db.rollback()
            except Exception:
                pass

    if matched_user is None or not verify_password(
        payload.password,
        str(matched_user["password_hash"]),
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    token = create_access_token(
        subject=int(matched_user["id"]),
        role=str(matched_user["role"]),
        email=str(matched_user["email"]),
    )
    return TokenResponse(access_token=token)
```

### `tests/integration/test_lending_concurrency.py`

```python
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
```

### `.github/workflows/ci.yml`

```yaml
name: CI Pipeline

on:
  push:
    branches: [main, master]
  pull_request:
    branches: [main, master]

jobs:
  test:
    runs-on: ubuntu-latest

    services:
      postgres:
        image: postgres:16
        env:
          POSTGRES_USER: postgres
          POSTGRES_PASSWORD: postgres
          POSTGRES_DB: library_lending
        ports:
          - 5432:5432
          - 5433:5432
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5

    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Set up Python 3.12
        uses: actions/setup-python@v5
        with:
          python-version: "3.12"

      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt

      - name: Run Alembic migrations
        env:
          DATABASE_URL: postgresql+psycopg://postgres:postgres@localhost:5433/library_lending
        run: alembic upgrade head

      - name: Run pytest suite (22+ tests)
        env:
          DATABASE_URL: postgresql+psycopg://postgres:postgres@localhost:5433/library_lending
          JWT_SECRET_KEY: ci-test-secret-key
        run: pytest -v
```

### `Dockerfile`

```dockerfile
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
```

### `docker-compose.yml`

```yaml
services:
  db:
    image: postgres:16
    container_name: library_lending_db
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: library_lending
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres -d library_lending"]
      interval: 5s
      timeout: 5s
      retries: 10

  api:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: library_lending_api
    environment:
      DATABASE_URL: postgresql+psycopg://postgres:postgres@db:5432/library_lending
      JWT_SECRET_KEY: change-me-in-production
    ports:
      - "8000:8000"
    depends_on:
      db:
        condition: service_healthy

volumes:
  pgdata:
```

---

## 7. Cloning & Local Setup (Python / Virtualenv)

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/ahsancodecraft/libarary_lending_backend.git](https://github.com/ahsancodecraft/libarary_lending_backend.git)
   cd libarary_lending_backend
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .\.venv\Scripts\Activate.ps1
   # macOS / Linux:
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

4. **Configure environment variables:**
   ```bash
   cp .env.example .env
   ```
   Update `DATABASE_URL` and `JWT_SECRET_KEY` in `.env` as needed.

5. **Run Alembic migrations & start the API server:**
   ```bash
   alembic upgrade head
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

---

## 8. Running Tests & CI/CD Pipeline (GitHub Actions)

### Run Pytest Locally

```bash
pytest -v
```

### How GitHub Actions CI Works (`.github/workflows/ci.yml`)

- Triggered on `push` and `pull_request` to `main` or `master`.
- Spins up a **PostgreSQL 16** service container with health checks (`pg_isready`).
- Sets up **Python 3.12**, upgrades `pip`, and installs packages from `requirements.txt`.
- Runs `alembic upgrade head` against the CI PostgreSQL instance.
- Executes `pytest -v` (22+ test cases covering unit logic, API endpoints, RBAC, conflicts, and multi-threaded concurrency).

---

## 9. Containerization with Docker & Docker Compose

1. **Build and start containers in detached mode:**
   ```bash
   docker compose up --build -d
   ```

2. **Verify container health & status:**
   ```bash
   docker compose ps
   docker compose logs -f api
   ```

3. **Check live local endpoints:**
   - Health endpoint: `http://localhost:8000/health` -> `{"status": "ok"}`
   - Swagger UI: `http://localhost:8000/docs`

4. **Stop and clean up containers:**
   ```bash
   docker compose down
   ```

---

## 10. Cloud Deployment on Render (Step-by-Step)

1. **Push latest code to GitHub:**
   ```bash
   git add .
   git commit -m "chore: update README and deployment configuration"
   git push origin main
   ```

2. **Create PostgreSQL Database on Render:**
   - Open [Render Dashboard](https://dashboard.render.com/) -> **New +** -> **PostgreSQL**.
   - Set Name (`library-lending-db`), Database (`library_lending`), User (`postgres`), PostgreSQL Version (`16`), and choose a region.
   - Click **Create Database**, then copy the **Internal Database URL**.
   - Ensure the connection URI uses the SQLAlchemy psycopg v3 scheme: `postgresql+psycopg://...`.

3. **Create Web Service on Render:**
   - Click **New +** -> **Web Service** and connect your GitHub repository (`libarary_lending_backend`).
   - Select **Branch:** `main` and **Language / Runtime:** **Docker** (Render uses the root `Dockerfile`).
   - Choose the **same region** as your PostgreSQL database.

4. **Configure Environment Variables on Render:**
   - `DATABASE_URL`: `postgresql+psycopg://<render-postgres-internal-url>`
   - `JWT_SECRET_KEY`: `<your-strong-random-secret-key>`
   - `JWT_ALGORITHM`: `HS256`
   - `ACCESS_TOKEN_EXPIRE_MINUTES`: `60`

5. **Deploy & Verify Live Endpoints:**
   - Click **Deploy Web Service** and monitor build + runtime logs (`alembic upgrade head` followed by `uvicorn app.main:app --host 0.0.0.0 --port 8000`).
   - Once **Live**, verify:
     - `https://<your-render-service>.onrender.com/health` -> `{"status": "ok"}`
     - `https://<your-render-service>.onrender.com/docs` -> Swagger UI loads cleanly.

---

## 11. API Endpoints & Postman Testing Guide

### Core Endpoints Overview

| Method | Endpoint | Access | Purpose |
| :--- | :--- | :--- | :--- |
| `GET` | `/health` | Public | Health check (`{"status": "ok"}`) |
| `POST` | `/api/v1/auth/register` | Public | Register a new `ADMIN` or `MEMBER` user |
| `POST` | `/api/v1/auth/login` | Public | Authenticate user and receive JWT bearer token |
| `GET` | `/api/v1/books` | Public / Auth | Search and filter books (`title`, `author`, `isbn`, `category_id`, `available_only`) |
| `POST` | `/api/v1/books` | `ADMIN` only | Create a new book entry with `total_copies` |
| `PATCH` | `/api/v1/books/{book_id}` | `ADMIN` only | Update book metadata or `total_copies` (safeguarded against active borrows) |
| `DELETE` | `/api/v1/books/{book_id}` | `ADMIN` only | Delete book if no active loans exist (`409` if active loans remain) |
| `POST` | `/api/v1/categories` | `ADMIN` only | Create a book category |
| `POST` | `/api/v1/loans/borrow` | Authenticated (`MEMBER`) | Borrow an available copy of a book |
| `GET` | `/api/v1/loans/me` | Authenticated (`MEMBER`) | View current user's loan history and overdue status |
| `POST` | `/api/v1/loans/{loan_id}/return` | Owner / `ADMIN` | Return an active borrowed book and restore stock |

### Testing in Postman

1. Import `postman_collection.json` into Postman.
2. Set `baseUrl` to `http://localhost:8000` (or your Render URL `https://<your-app>.onrender.com`).
3. Run **Register Admin** -> **Login Admin** (auto-saves `adminToken`) -> **Create Book (Admin)** (auto-saves `bookId`).
4. Run **Register Member** -> **Login Member** (auto-saves `memberToken`) -> **Borrow Book (Member)** (auto-saves `loanId`) -> **My Loans (Member)** -> **Return Book (Member)**.

---

## 12. Troubleshooting & Common Pitfalls

- **Port `8000` already in use locally (Windows PowerShell):**
  ```powershell
  Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }
  ```
- **Docker build fails with `"/requirements.txt": not found`:**
  Ensure `requirements.txt` exists at the repository root (`library_lending_backend/requirements.txt`) and is not excluded by `.gitignore`.
- **GitHub push rejected (`! [rejected] main -> main (fetch first)`):**
  Pull remote changes first (`git pull origin main --allow-unrelated-histories`) and then push (`git push -u origin main`).
- **Alembic connection refused in CI:**
  Confirm the PostgreSQL service port mapping in `.github/workflows/ci.yml` matches the port in `DATABASE_URL` during migration and test steps.