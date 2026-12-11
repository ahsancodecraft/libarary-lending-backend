from datetime import datetime, timezone
from decimal import Decimal
import pytest

from app.domain.fine_policy import (
    FinePolicy,
    GracePeriodFinePolicy,
    StandardDailyFinePolicy,
)


def test_standard_daily_fine_policy_on_time_and_late() -> None:
    policy: FinePolicy = StandardDailyFinePolicy()
    due_date = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)

    on_time = datetime(2026, 12, 10, 18, 0, tzinfo=timezone.utc)
    assert policy.calculate_fine(due_date, on_time) == Decimal("0.00")

    late_3_days = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)
    assert policy.calculate_fine(due_date, late_3_days) == Decimal("4.50")


def test_grace_period_fine_policy_applies_after_grace_days() -> None:
    policy: FinePolicy = GracePeriodFinePolicy(
        grace_days=2,
        daily_rate=Decimal("1.50"),
    )
    due_date = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)

    within_grace = datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc)
    assert policy.calculate_fine(due_date, within_grace) == Decimal("0.00")

    past_grace_1_day = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)
    assert policy.calculate_fine(due_date, past_grace_1_day) == Decimal("1.50")


def test_fine_policy_rejects_negative_inputs() -> None:
    with pytest.raises(ValueError, match="Daily fine rate cannot be negative"):
        StandardDailyFinePolicy(daily_rate=Decimal("-1.00"))

    with pytest.raises(ValueError, match="Grace days cannot be negative"):
        GracePeriodFinePolicy(grace_days=-1)