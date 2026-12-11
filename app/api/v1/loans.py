import logging

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.v1.deps import (
    CurrentUser,
    get_current_user,
    get_loan_service,
)
from app.schemas.loan import BorrowRequest, LoanResponse
from app.services.loan_service import (
    BookUnavailableError,
    DuplicateActiveLoanError,
    LoanAlreadyReturnedError,
    LoanBookNotFoundError,
    LoanForbiddenError,
    LoanNotFoundError,
    LoanService,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/loans", tags=["Loans"])


@router.post(
    "/borrow",
    response_model=LoanResponse,
    status_code=status.HTTP_201_CREATED,
)
def borrow_book(
    payload: BorrowRequest,
    current_user: CurrentUser = Depends(get_current_user),
    loan_service: LoanService = Depends(get_loan_service),
) -> dict[str, object]:
    try:
        loan = loan_service.borrow_book(
            user_id=current_user.id,
            book_id=payload.book_id,
        )
        logger.info(
            "borrow_success loan_id=%s book_id=%s user_id=%s",
            loan.get("id"),
            payload.book_id,
            current_user.id,
        )
        return loan
    except LoanBookNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except (BookUnavailableError, DuplicateActiveLoanError) as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.post(
    "/{loan_id}/return",
    response_model=LoanResponse,
    status_code=status.HTTP_200_OK,
)
def return_book(
    loan_id: int,
    current_user: CurrentUser = Depends(get_current_user),
    loan_service: LoanService = Depends(get_loan_service),
) -> dict[str, object]:
    try:
        loan = loan_service.return_book(
            loan_id=loan_id,
            actor_user_id=current_user.id,
            actor_role=current_user.role,
        )
        logger.info(
            "return_success loan_id=%s book_id=%s actor_user_id=%s status=%s",
            loan.get("id"),
            loan.get("book_id"),
            current_user.id,
            loan.get("status"),
        )
        return loan
    except LoanNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except LoanForbiddenError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc
    except LoanAlreadyReturnedError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.get(
    "/me",
    response_model=list[LoanResponse],
    status_code=status.HTTP_200_OK,
)
def list_my_loans(
    current_user: CurrentUser = Depends(get_current_user),
    loan_service: LoanService = Depends(get_loan_service),
) -> list[dict[str, object]]:
    return loan_service.list_member_loans(user_id=current_user.id)