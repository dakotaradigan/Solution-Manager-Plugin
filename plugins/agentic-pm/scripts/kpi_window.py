#!/usr/bin/env python3
"""Before and now numbers from a metrics CSV. Standard library only.

    python3 kpi_window.py METRICS.csv --date-col week_start \
        --metrics trial_to_paid_pct,invite_by_day3_pct [--release 2026-12-14] [--window 4] [--actual last|mean] [--json]

For each metric:
- baseline: mean of the last WINDOW rows dated before the release,
- actual:   the latest row on or after the release (--actual last, the default),
            or the mean of the last WINDOW rows on or after it (--actual mean),
- rows_after: how many rows exist on or after the release.

Without --release, the last WINDOW rows count as "after", so you see how the
numbers move before anything shipped.

Dates must be ISO dates (YYYY-MM-DD). Blank cells are skipped. Numbers may carry a
%, a currency sign or thousands commas, as spreadsheet exports do.
Exit code 2 on bad input, 1 when a metric has no rows after the release.
"""

import argparse
import csv
import json
import re
import sys


def number(cell):
    """'8.1%', '$1,200' and '8.1' are numbers. Anything else raises ValueError."""
    return float(re.sub(r"[%$€£\s]|,(?=\d{3}(?!\d))", "", cell))


def summarize(rows, date_col, release, metrics, window=4, actual="last"):
    rows = sorted(rows, key=lambda r: r[date_col])
    release = release or rows[-min(window, len(rows))][date_col]
    before = [r for r in rows if r[date_col] < release]
    after = [r for r in rows if r[date_col] >= release]
    out = {}
    for m in metrics:
        pre = [number(r[m]) for r in before if (r.get(m) or "").strip()][-window:]
        post = [number(r[m]) for r in after if (r.get(m) or "").strip()]
        if not post:
            value = None
        elif actual == "mean":
            value = sum(post[-window:]) / len(post[-window:])
        else:
            value = post[-1]
        out[m] = {
            "baseline": round(sum(pre) / len(pre), 3) if pre else None,
            "actual": round(value, 3) if value is not None else None,
            "rows_before": len(pre),
            "rows_after": len(post),
            "latest": after[-1][date_col] if after else None,
        }
    return out


def main(argv):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("csv")
    p.add_argument("--date-col", required=True)
    p.add_argument("--release", help="First date the change was live (YYYY-MM-DD). Default: the last WINDOW rows are 'now'")
    p.add_argument("--metrics", required=True, help="Comma-separated column names")
    p.add_argument("--window", type=int, default=4)
    p.add_argument("--actual", choices=["last", "mean"], default="last")
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    with open(a.csv, newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    metrics = [m.strip() for m in a.metrics.split(",") if m.strip()]
    missing = [c for c in [a.date_col, *metrics] if rows and c not in rows[0]]
    if not rows or missing:
        print(f"Bad input: no rows, or missing columns {missing}", file=sys.stderr)
        return 2
    bad_dates = [d for d in [*([a.release] if a.release else []), *(r[a.date_col] for r in rows)] if not re.match(r"\d{4}-\d{2}-\d{2}", d or "")]
    if bad_dates:
        print(f"Bad input: dates must be YYYY-MM-DD, got {bad_dates[0]!r}", file=sys.stderr)
        return 2
    try:
        result = summarize(rows, a.date_col, a.release, metrics, a.window, a.actual)
    except ValueError as exc:
        print(f"Bad input: a metric cell is not a number ({exc})", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(result, indent=2))
    else:
        for m, r in result.items():
            print(f"{m:28} baseline {r['baseline']!s:>8}  actual {r['actual']!s:>8}  "
                  f"({r['rows_before']} rows before, {r['rows_after']} after, latest {r['latest']})")
    return 1 if any(r["actual"] is None for r in result.values()) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
