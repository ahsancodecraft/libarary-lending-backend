from fastapi import APIRouter

from app.api.v1 import auth, books, categories, loans

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(categories.router)
api_router.include_router(books.router)
api_router.include_router(loans.router)

__all__ = ["api_router"]