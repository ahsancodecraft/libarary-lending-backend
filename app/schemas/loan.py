from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


LoanStatus = Literal["ACTIVE", "OVERDUE", "RETURNED", "RETURNED_LATE"]


class BorrowRequest(BaseModel):
    book_id: int = Field(..., gt=0)


class LoanResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    book_id: int
    borrowed_at: datetime
    due_date: datetime
    returned_at: datetime | None = None
    status: LoanStatus
    fine_amount: Decimal = Decimal("0.00")
    is_overdue: bool = False