#!/usr/bin/env python3
"""Run the Agentic-PM eval suite.

1. Lint the handoff templates.
2. Check the golden fixture: it must pass with no issues.
3. Break the golden fixture in known ways: each break must be caught with the
   expected issue code. This proves the checker catches what it claims to.

Usage: python3 evals/run_evals.py
Exit code is 0 when every case behaves as expected.
"""

import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "plugins" / "agentic-pm" / "scripts"))
import check_handoffs as ch  # noqa: E402

GOLDEN = ROOT / "evals" / "fixtures" / "onboarding-checklist"


def edit(file, old, new):
    def apply(d):
        p = d / file
        text = p.read_text()
        assert old in text, f"mutation target not found in {file}: {old!r}"
        p.write_text(text.replace(old, new, 1))
    return apply


def remove(file):
    return lambda d: (d / file).unlink()


def drop_section(file, title):
    def apply(d):
        p = d / file
        p.write_text(re.sub(r"^## " + re.escape(title) + r"\n.*?(?=^## )", "", p.read_text(), flags=re.M | re.S))
    return apply


# (name, mutation, expected issue code)
NEGATIVE_CASES = [
    ("build without Gate A", remove("gate-a-decision.md"), "GATE_A_MISSING"),
    ("build after NO-GO", edit("gate-a-decision.md", "Decision: GO", "Decision: NO-GO"), "GATE_A_NOT_GO"),
    ("unknown decision value", edit("gate-b-review.md", "Decision: CONTINUE", "Decision: MAYBE"), "BAD_DECISION"),
    ("story traces to unknown KPI", edit("product-slice.md", "- Traces to: KPI-2\n", "- Traces to: KPI-9\n"), "UNKNOWN_KPI"),
    ("story cites unknown evidence", edit("product-slice.md", "- Evidence: E-2", "- Evidence: E-7"), "UNKNOWN_EVIDENCE"),
    ("story with no KPI trace", edit("product-slice.md", "- Traces to: KPI-2\n", ""), "STORY_NO_TRACE"),
    ("story with no acceptance criteria",
     edit("product-slice.md", "  - [ ] Given the checklist is open", "  Given the checklist is open"), "STORY_NO_AC"),
    ("backlog cites unknown evidence", edit("outcome-contract.md", "| 0.26 | E-3 |", "| 0.26 | E-8 |"), "UNKNOWN_EVIDENCE"),
    ("score does not match formula", edit("outcome-contract.md", "| 0.75 | 1.00 |", "| 0.75 | 1.50 |"), "SCORE_MISMATCH"),
    ("backlog not sorted by score",
     edit("outcome-contract.md", "| 3 | 0.5 | 0.38 |", "| 3 | 0.5 | 0.38 |\n| 4 | Dark mode | customer-request | 1 | 1 | 5 | 1 | 2.50 | E-2 |"),
     "RANK_ORDER"),
    ("required section missing", drop_section("evidence-pack.md", "Gaps and open questions"), "MISSING_SECTION"),
    ("placeholder left in", edit("option-assessment.md", "O-1, the side-panel", "{{option}}, the side-panel"), "PLACEHOLDER"),
    ("upstream file missing", remove("option-assessment.md"), "MISSING_UPSTREAM"),
    ("story not verified by QA", edit("delivery-evidence.md", "| S-2 | Invite sent", "| S-1 | Invite sent"), "STORY_NOT_VERIFIED"),
    ("KPI not reviewed at Gate B", edit("gate-b-review.md", "| KPI-2 | 38%", "| KPI-3 | 38%"), "KPI_NOT_REVIEWED"),
    ("no front matter", edit("evidence-pack.md", "---\nartifact: evidence-pack", "artifact: evidence-pack"), "MISSING_FRONT_MATTER"),
]


def main():
    failures = 0

    lint = ch.lint_templates()
    print(f"{'PASS' if not lint else 'FAIL'}  templates lint")
    for i in lint:
        print(f"      {i.code} {i.file}: {i.message}")
    failures += bool(lint)

    golden = ch.check_feature(GOLDEN)
    print(f"{'PASS' if not golden else 'FAIL'}  golden fixture has no issues")
    for i in golden:
        print(f"      {i.code} {i.file}: {i.message}")
    failures += bool(golden)

    for name, mutate, expected in NEGATIVE_CASES:
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp) / GOLDEN.name
            shutil.copytree(GOLDEN, work)
            mutate(work)
            codes = {i.code for i in ch.check_feature(work)}
        ok = expected in codes
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'}  catches: {name} -> {expected}" + ("" if ok else f" (got {sorted(codes)})"))

    total = 2 + len(NEGATIVE_CASES)
    print(f"\n{total - failures}/{total} eval cases passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
