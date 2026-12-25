"""S-2: read a custodian file into positions."""

import csv
import io
import math
import re
from dataclasses import dataclass, field
from typing import Optional

from intake.security_master import lookup
from intake.settings import require_smart_intake

# D-1: the two formats we read. The cost basis column tells them apart.
FORMATS = {  # custodian: (separator, cost basis column)
    "schwab": (",", "Cost Basis"),
    "fidelity": ("|", "Cost Basis Total"),
}
TOTAL = re.compile(r"((account|grand) )?totals?", re.I)  # a line that sums the others, and not a position


@dataclass
class ParsedPosition:
    raw_symbol: str
    security_id: Optional[str]  # None: not in the security master
    quantity: Optional[float]
    cost_basis: Optional[float]  # D-2: None when the file does not have it, never 0

    @property
    def for_review(self):
        return None in (self.security_id, self.quantity, self.cost_basis)


@dataclass
class HoldingsFile:
    filename: str
    custodian: str = "unknown"
    status: str = "manual parse"  # or "parsed"
    positions: list = field(default_factory=list)

    @property
    def for_review(self):
        return [p for p in self.positions if p.for_review]


def _number(text):
    """The number in a cell, or None for an empty cell or text such as N/A or inf."""
    try:
        number = float((text or "").replace("$", "").replace(",", ""))
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def _read(text):
    """Return (custodian, rows as dicts), or (None, []) for a format that we do not read."""
    lines = text.splitlines(keepends=True)
    for start, header in enumerate(lines):  # custodians put the account and the date above the header
        for custodian, (separator, basis) in FORMATS.items():
            if {"Symbol", "Quantity", basis} <= {name.strip() for name in header.split(separator)}:
                rows = csv.DictReader(io.StringIO("".join(lines[start:])), delimiter=separator, skipinitialspace=True)
                rows.fieldnames = [name.strip() for name in rows.fieldnames]
                try:
                    return custodian, list(rows)
                except csv.Error:  # a broken file, such as a quote that never ends: a person reads it
                    return None, []
    return None, []


def upload_file(account, filename, content):
    """Attach a file to an account. A format that we do not read is accepted and flagged for an analyst."""
    require_smart_intake()
    text = content.decode("utf-8-sig", errors="replace") if isinstance(content, bytes) else content
    custodian, rows = _read(text)
    holdings = HoldingsFile(filename)
    if custodian:
        holdings.custodian, holdings.status = custodian, "parsed"
        basis = FORMATS[custodian][1]
        for row in rows:
            symbol = (row["Symbol"] or "").strip()
            if TOTAL.fullmatch(symbol):
                continue
            holdings.positions.append(ParsedPosition(symbol, lookup(symbol), _number(row["Quantity"]), _number(row[basis])))
    account.files.append(holdings)
    return holdings
