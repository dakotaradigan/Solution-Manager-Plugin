"""Transition requests and their accounts."""

import itertools
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

from intake import notify
from intake.settings import require_smart_intake

_ids = itertools.count(1)
EVENTS = []  # published events, kept in memory: (name, payload)


class ValidationError(ValueError):
    def __init__(self, missing):
        self.missing = missing
        super().__init__("Missing required fields: " + ", ".join(missing))


@dataclass
class Account:
    type: str
    tax_id: str
    files: list = field(default_factory=list)


@dataclass
class TransitionRequest:
    id: str
    household: str
    submitted_by: str
    submitted_at: datetime
    accounts: list = field(default_factory=list)
    completed_at: Optional[datetime] = None  # minus submitted_at: KPI-2
    proposal_sent_at: Optional[datetime] = None  # minus submitted_at: KPI-1


def _new_request(household, submitted_by, accounts):
    return TransitionRequest(
        id=f"TR-{next(_ids):05d}",
        household=household,
        submitted_by=submitted_by,
        submitted_at=datetime.now(timezone.utc),
        accounts=list(accounts),
    )


def create_request(household, submitted_by, account):
    """Create a request for one account. Kept for existing callers."""
    return _new_request(household, submitted_by, [account])


def missing_fields(household, accounts):
    missing = [] if (household or "").strip() else ["household"]
    if not accounts:
        missing.append("accounts")
    for i, acc in enumerate(accounts, start=1):
        for name in ("type", "tax_id"):
            if not (getattr(acc, name) or "").strip():
                missing.append(f"account {i}: {name}")
        if not acc.files:
            missing.append(f"account {i}: file")
    return missing


def submit_request(household, submitted_by, accounts):
    """S-1 and S-3: one request per household, all accounts linked, receipt sent.

    Raises ValidationError naming every missing field; nothing is saved then.
    """
    require_smart_intake()
    missing = missing_fields(household, accounts)
    if missing:
        raise ValidationError(missing)
    req = _new_request(household, submitted_by, accounts)
    EVENTS.append(("transition_request.submitted", {"id": req.id}))
    notify.send_email(
        submitted_by,
        f"Transition request {req.id} received",
        f"We received the transition request for {household}. Your request ID is {req.id}.",
    )
    return req


def record_step(request, step):
    """S-3: store when the request was complete or its proposal was sent. The first time counts."""
    require_smart_intake()
    name = {"complete": "completed_at", "proposal_sent": "proposal_sent_at"}[step]
    if getattr(request, name) is None:
        setattr(request, name, datetime.now(timezone.utc))
