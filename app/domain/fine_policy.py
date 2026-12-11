from datetime import datetime
from decimal import Decimal
from typing import Protocol


class FinePolicy(Protocol):
    """Contract for calculating overdue fines from due date and return timestamp."""

    def calculate_fine(self, due_date: datetime, returned_at: datetime) -> Decimal:
        ...


class StandardDailyFinePolicy:
    """Calculates a flat daily fine for each overdue calendar day after due_date."""

    def __init__(self, daily_rate: Decimal = Decimal("1.50")) -> None:
        if daily_rate < Decimal("0.00"):
            raise ValueError("Daily fine rate cannot be negative")
        self.daily_rate = daily_rate

    def calculate_fine(self, due_date: datetime, returned_at: datetime) -> Decimal:
        overdue_days = max(0, (returned_at.date() - due_date.date()).days)
        return (self.daily_rate * Decimal(overdue_days)).quantize(Decimal("0.01"))


class GracePeriodFinePolicy:
    """Grants a grace period in days before charging daily overdue fines."""

    def __init__(
        self,
        grace_days: int = 2,
        daily_rate: Decimal = Decimal("1.50"),
    ) -> None:
        if grace_days < 0:
            raise ValueError("Grace days cannot be negative")
        if daily_rate < Decimal("0.00"):
            raise ValueError("Daily fine rate cannot be negative")
        self.grace_days = grace_days
        self.daily_rate = daily_rate

    def calculate_fine(self, due_date: datetime, returned_at: datetime) -> Decimal:
        overdue_days = max(0, (returned_at.date() - due_date.date()).days)
        chargeable_days = max(0, overdue_days - self.grace_days)
        return (self.daily_rate * Decimal(chargeable_days)).quantize(Decimal("0.01"))