from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.api.v1.deps import (
    CurrentUser,
    get_current_user,
    get_book_service,
    require_admin,
)
from app.schemas.book import (
    BookCreateRequest,
    BookResponse,
    BookUpdateRequest,
)
from app.services.book_service import (
    BookHasActiveLoansError,
    BookNotFoundError,
    BookService,
    DuplicateIsbnError,
    InvalidInventoryError,
)

router = APIRouter(prefix="/books", tags=["Books"])


@router.post(
    "",
    response_model=BookResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_book(
    payload: BookCreateRequest,
    current_user: CurrentUser = Depends(get_current_user),
    book_service: BookService = Depends(get_book_service),
) -> object:
    require_admin(current_user)
    try:
        return book_service.create_book(
            category_id=payload.category_id,
            isbn=payload.isbn,
            title=payload.title,
            author=payload.author,
            total_copies=payload.total_copies,
        )
    except DuplicateIsbnError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    except InvalidInventoryError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.get(
    "",
    response_model=list[BookResponse],
    status_code=status.HTTP_200_OK,
)
def list_books(
    title: str | None = Query(default=None, max_length=255),
    author: str | None = Query(default=None, max_length=255),
    available_only: bool = Query(default=False),
    book_service: BookService = Depends(get_book_service),
) -> list[object]:
    return book_service.list_books(
        title=title,
        author=author,
        available_only=available_only,
    )


@router.patch(
    "/{book_id}",
    response_model=BookResponse,
    status_code=status.HTTP_200_OK,
)
def update_book(
    book_id: int,
    payload: BookUpdateRequest,
    current_user: CurrentUser = Depends(get_current_user),
    book_service: BookService = Depends(get_book_service),
) -> object:
    require_admin(current_user)
    book = book_service.book_repo.get_by_id(book_id)
    if book is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Book not found",
        )

    if payload.total_copies is not None:
        try:
            book = book_service.update_copies(
                book_id=book_id,
                new_total_copies=payload.total_copies,
            )
        except BookNotFoundError as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=str(exc),
            ) from exc
        except InvalidInventoryError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc

    if isinstance(book, dict):
        if payload.title is not None:
            book["title"] = payload.title
        if payload.author is not None:
            book["author"] = payload.author
        if payload.category_id is not None:
            book["category_id"] = payload.category_id
    return book_service.book_repo.save(book)


@router.delete(
    "/{book_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_book(
    book_id: int,
    current_user: CurrentUser = Depends(get_current_user),
    book_service: BookService = Depends(get_book_service),
) -> Response:
    require_admin(current_user)
    try:
        book_service.delete_book(book_id=book_id)
    except BookNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except BookHasActiveLoansError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)