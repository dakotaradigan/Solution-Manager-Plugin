"""Run one case of the test set: read a custodian file and print what the analyst sees.

    python3 -m tests.run_case "<the text of the file>"
"""

import os
import sys

from intake.files import upload_file
from intake.requests import Account


def show(number):
    return "empty" if number is None else f"{number:.10g}"


def main(text):
    os.environ["SMART_INTAKE"] = "on"
    holdings = upload_file(Account("taxable", "made up"), "case.csv", text)
    if holdings.status == "manual parse":
        print(holdings.status)
        return
    count = len(holdings.positions)
    print(f"{holdings.custodian}, {count} position{'' if count == 1 else 's'}")
    for p in holdings.positions:
        print(f"{p.raw_symbol or '(no symbol)'}: quantity {show(p.quantity)}, cost basis {show(p.cost_basis)}{', for review' if p.for_review else ''}")


if __name__ == "__main__":
    main(sys.argv[1])
