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