"""Transition requests and their accounts."""

import itertools
from dataclasses import dataclass, field
from datetime import datetime, timezone

_ids = itertools.count(1)


@dataclass
class Account:
    type: str
    tax_id: str


@dataclass
class TransitionRequest:
    id: str
    household: str
    submitted_by: str
    submitted_at: datetime
    accounts: list = field(default_factory=list)


def create_request(household, submitted_by, account):
    """Create a request for one account. No validation yet."""
    return TransitionRequest(
        id=f"TR-{next(_ids):05d}",
        household=household,
        submitted_by=submitted_by,
        submitted_at=datetime.now(timezone.utc),
        accounts=[account],
    )
