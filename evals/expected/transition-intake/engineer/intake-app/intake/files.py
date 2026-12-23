"""S-2: custodian file upload and parsing."""

import csv
import io
from dataclasses import dataclass, field

from intake.security_master import lookup
from intake.settings import require_smart_intake

MANUAL_EXTENSIONS = (".pdf", ".png", ".jpg", ".jpeg", ".tif", ".tiff")

# D-1: Schwab and Fidelity CSV only. Header names per custodian.
CSV_LAYOUTS = {
    "schwab": {"symbol": "Symbol", "quantity": "Quantity", "cost_basis": "Cost Basis"},
    "fidelity": {"symbol": "Symbol", "quantity": "Quantity", "cost_basis": "Cost Basis Total"},
}


@dataclass
class ParsedPosition:
    raw_symbol: str
    security_id: str
    quantity: float
    cost_basis: float
    mapped: bool


@dataclass
class HoldingsFile:
    filename: str
    custodian: str
    format: str
    status: str  # parsed | manual parse
    positions: list = field(default_factory=list)
    rows: int = 0

    @property
    def for_review(self):
        return [p for p in self.positions if not p.mapped]


def _detect_layout(header):
    names = {h.strip() for h in header}
    if "Cost Basis Total" in names:
        return "fidelity"
    if "Cost Basis" in names:
        return "schwab"
    return None


def _number(text):
    text = (text or "").replace("$", "").replace(",", "").strip()
    return float(text) if text else 0.0


def upload_file(account, filename, content):
    """Attach a file to an account. CSVs are parsed now; PDFs and images are flagged for manual parsing."""
    require_smart_intake()
    lower = filename.lower()
    if lower.endswith(MANUAL_EXTENSIONS):
        hf = HoldingsFile(filename, "unknown", lower.rsplit(".", 1)[-1], "manual parse")
    else:
        text = content.decode("utf-8-sig") if isinstance(content, bytes) else content
        reader = csv.reader(io.StringIO(text))
        header = next(reader, [])
        custodian = _detect_layout(header)
        if custodian is None:
            hf = HoldingsFile(filename, "unknown", "csv", "manual parse")
        else:
            cols = {name: header.index(col) for name, col in CSV_LAYOUTS[custodian].items()}
            hf = HoldingsFile(filename, custodian, "csv", "parsed")
            for row in reader:
                if not any(cell.strip() for cell in row):
                    continue
                hf.rows += 1
                symbol = row[cols["symbol"]].strip()
                security_id = lookup(symbol)
                hf.positions.append(ParsedPosition(
                    raw_symbol=symbol,
                    security_id=security_id,
                    quantity=_number(row[cols["quantity"]]),
                    cost_basis=_number(row[cols["cost_basis"]]),
                    mapped=security_id is not None,
                ))
    account.files.append(hf)
    return hf
