#!/usr/bin/env python3
"""Compute one fact from a CSV file, so that a number in an Evidence Pack can be checked again.

    python3 facts.py requests.csv "share(custodian = Schwab)"
    python3 facts.py requests.csv "median(days where complexity = standard and month >= 2026-01)"

A fact is count(...), share(...), mean(...) or median(...). count and share take a condition,
mean and median take a column. "where" picks the rows. A share is a percentage.
"""

import csv
import re
import statistics
import sys

from kpi_window import number


def compute(path, fact):
    """The value of a fact. Raises ValueError with the reason when it cannot be computed."""
    match = re.fullmatch(r"\s*(count|share|mean|median)\((.*?)(?:\bwhere\b(.*))?\)\s*", fact)
    if not match:
        raise ValueError(f"'{fact}' is not a fact such as share(status = open)")
    kind, what, where = match.group(1), match.group(2).strip(), match.group(3) or ""
    rows = [r for r in table(path) if holds(r, where)]
    if kind == "count":
        return sum(holds(r, what) for r in rows)
    if not rows:
        raise ValueError("no row matches")
    if kind == "share":
        return 100 * sum(holds(r, what) for r in rows) / len(rows)
    values = [number(cell(r, what)) for r in rows if cell(r, what)]
    return (statistics.fmean if kind == "mean" else statistics.median)(values)


def table(path):
    """The rows as dicts. Finds the separator (a comma, a semicolon or a tab), and the header below a title."""
    best, found = -1, []
    for delimiter in ",;\t":
        with open(path, newline="", encoding="utf-8-sig") as fh:
            lines = [line for line in csv.reader(fh, delimiter=delimiter) if any(line)]
        filled = [sum(map(bool, line)) for line in lines]
        start = next((i for i, n in enumerate(filled) if 2 * n > max(filled)), 0)
        fit = sum(len(line) == len(lines[start]) > 1 for line in lines[start:])
        if fit > best:
            best, found = fit, lines[start:]
    if not found:
        raise ValueError("the file is empty")
    header, *rows = found
    return [dict(zip(header, row + [""] * (len(header) - len(row)))) for row in rows]


def holds(row, conditions):
    """Is every 'column = value' of the text true for this row? An empty text is always true."""
    for condition in filter(None, map(str.strip, re.split(r"\band\b", conditions))):
        match = re.fullmatch(r"(.+?)\s*(!=|>=|<=|=|>|<)\s*(.*)", condition)
        if not match:
            raise ValueError(f"'{condition}' is not a condition such as status = open")
        a, b = cell(row, match.group(1)), match.group(3)
        try:
            a, b = number(a), number(b)
        except ValueError:  # words and ISO dates compare as text
            a, b = a.lower(), b.lower()
        if not {"=": a == b, "!=": a != b, ">": a > b, ">=": a >= b, "<": a < b, "<=": a <= b}[match.group(2)]:
            return False
    return True


def cell(row, column):
    if column not in row:
        raise ValueError(f"there is no column '{column}'")
    return row[column].strip()


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__.strip())
    try:
        print(f"{sys.argv[2]} = {round(compute(*sys.argv[1:]), 1):g}")
    except (ValueError, OSError) as why:
        sys.exit(f"Cannot compute this: {why}")
