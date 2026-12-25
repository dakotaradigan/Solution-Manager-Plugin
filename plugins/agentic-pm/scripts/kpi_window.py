#!/usr/bin/env python3
"""Before and now numbers from a metrics CSV, with an honest range. Standard library only.

    python3 kpi_window.py METRICS.csv --date-col week_start \
        --metrics trial_to_paid_pct/trials_started,revenue [--release 2026-12-14] [--window 12] [--json]

"a/b" means: column a is a percentage (or a number per 100) of the count in column b.
Write it when you have the count. A small count then gives a wide range.

For each metric:
- before: the mean of the last WINDOW periods before the release,
- now:    the mean of the last WINDOW periods on or after the release,
- range:  where the real number of "now" is, in 9 of 10 cases,
- change: now minus before, and its range,
- reading: up, down, "can be chance" (the range of the change holds 0), or "too early"
  (fewer than 4 periods after the release).

The range comes from how much the periods differ from each other, and from the count when
there is one. It takes the wider range of the two. One week can never decide.

Without --release, the last 4 periods are "now", so you see how the numbers move today.

Dates must be ISO dates (YYYY-MM-DD). Leave out a period that is not finished. Blank cells
are skipped. Numbers may carry a %, a currency sign or thousands commas.
Exit code 2 on bad input, 1 when a metric has no rows after the release.
"""

import argparse
import csv
import json
import math
import re
import statistics
import sys

MIN_PERIODS = 4
Z90 = 1.645
T90 = (6.314, 2.920, 2.353, 2.132, 2.015, 1.943, 1.895, 1.860, 1.833, 1.812, 1.796)  # Student's t, by periods minus 1


def number(cell):
    """'8.1%', '$1,200' and '8.1' are numbers. Anything else raises ValueError."""
    return float(re.sub(r"[%$€£\s]|,(?=\d{3}(?!\d))", "", cell))


def mean_and_margin(rows, metric, count):
    """The mean of the periods, and how far the real number can be from it. The margin is None for too few periods."""
    values = [number(r[metric]) for r in rows]
    if not values:
        return None, None
    counts = [number(r[count]) for r in rows] if count else [1] * len(rows)
    total = sum(counts)
    mean = sum(v * c for v, c in zip(values, counts)) / total if total else statistics.fmean(values)
    if len(values) < MIN_PERIODS:
        return mean, None
    margin = (T90 + (1.78,))[min(len(values) - 2, len(T90))] * statistics.stdev(values) / math.sqrt(len(values))
    if count and total and 0 <= mean <= 100:
        margin = max(margin, 100 * Z90 * math.sqrt(mean / 100 * (1 - mean / 100) / total))
    return mean, margin


def summarize(rows, date_col, release, metrics, window=12):
    rows = sorted(rows, key=lambda r: r[date_col])
    release = release or rows[-min(MIN_PERIODS, len(rows))][date_col]
    out = {}
    for name in metrics:
        metric, _, count = name.partition("/")
        filled = [r for r in rows if all((r.get(c) or "").strip() for c in (metric, count) if c)]
        old, new = [r for r in filled if r[date_col] < release][-window:], [r for r in filled if r[date_col] >= release][-window:]
        (before, margin_before), (now, margin) = mean_and_margin(old, metric, count), mean_and_margin(new, metric, count)
        change = now - before if None not in (now, before) else None
        margin_change = math.hypot(margin, margin_before) if None not in (margin, margin_before) else None
        if now is None:
            reading = "no data"
        elif margin is None:
            reading = f"too early: {len(new)} of {MIN_PERIODS} periods"
        elif margin_change is None:
            reading = "not enough periods before to compare"
        else:
            reading = "can be chance" if abs(change) <= margin_change else "up" if change > 0 else "down"
        out[metric] = {"before": rounded(before), "now": rounded(now), "range": span(now, margin), "change": rounded(change),
                       "change_range": span(change, margin_change), "reading": reading, "periods_before": len(old), "periods_now": len(new),
                       "from": new[0][date_col] if new else None, "to": new[-1][date_col] if new else None}
    return out


def rounded(value):
    return None if value is None else round(value, 2)


def span(middle, margin):
    return None if middle is None or margin is None else [round(middle - margin, 2), round(middle + margin, 2)]


def main(argv):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("csv")
    p.add_argument("--date-col", required=True)
    p.add_argument("--release", help="First date the change was live (YYYY-MM-DD). Default: the last 4 periods are 'now'")
    p.add_argument("--metrics", required=True, help="Column names with commas between them. 'a/b' when a is a percentage of the count in b")
    p.add_argument("--window", type=int, default=12)
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    with open(a.csv, newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    metrics = [m.strip() for m in a.metrics.split(",") if m.strip()]
    missing = [c for c in [a.date_col, *(c for m in metrics for c in m.split("/"))] if rows and c not in rows[0]]
    if not rows or missing:
        print(f"Bad input: no rows, or missing columns {missing}", file=sys.stderr)
        return 2
    bad_dates = [d for d in [*([a.release] if a.release else []), *(r[a.date_col] for r in rows)] if not re.match(r"\d{4}-\d{2}-\d{2}", d or "")]
    if bad_dates:
        print(f"Bad input: dates must be YYYY-MM-DD, got {bad_dates[0]!r}", file=sys.stderr)
        return 2
    try:
        result = summarize(rows, a.date_col, a.release, metrics, a.window)
    except ValueError as exc:
        print(f"Bad input: a metric cell is not a number ({exc})", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(result, indent=2))
    else:
        for m, r in result.items():
            low_high = lambda pair: f"({pair[0]:g} to {pair[1]:g})" if pair else "(no range)"
            print(f"{m}: before {r['before']}, now {r['now']} {low_high(r['range'])}, change {r['change']} {low_high(r['change_range'])}: "
                  f"{r['reading']}. {r['periods_before']} periods before, {r['periods_now']} now ({r['from']} to {r['to']})")
    return 1 if any(r["now"] is None for r in result.values()) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
