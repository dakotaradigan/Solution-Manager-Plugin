#!/usr/bin/env python3
"""Run the Agentic-PM eval suite.

1. Lint the handoff templates.
2. Check the golden fixture: it must pass with no issues.
3. Put the golden fixture into other valid states (waiting at a gate, HOLD,
   raw numbers beside bands): each must still pass.
4. Break the golden fixture in known ways: each break must be caught with the
   expected issue code. This proves the checker catches what it claims to.

Usage: python3 evals/run_evals.py
Exit code is 0 when every case behaves as expected.
"""

import csv
import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "plugins" / "agentic-pm" / "scripts"))
import check_handoffs as ch  # noqa: E402

GOLDEN = ROOT / "evals" / "fixtures" / "onboarding-checklist"
METRICS = ROOT / "sample-data" / "metrics" / "trial-funnel.csv"


def edit(file, old, new):
    def apply(d):
        p = d / file
        text = p.read_text()
        assert old in text, f"mutation target not found in {file}: {old!r}"
        p.write_text(text.replace(old, new, 1))
    return apply


def remove(*files):
    def apply(d):
        for f in files:
            (d / f).unlink()
    return apply


def drop_section(file, title):
    def apply(d):
        p = d / file
        p.write_text(re.sub(r"^## " + re.escape(title) + r"\n.*?(?=^## )", "", p.read_text(), flags=re.M | re.S))
    return apply


def drop_lines(file, pattern):
    def apply(d):
        p = d / file
        lines = p.read_text().splitlines(keepends=True)
        kept = [l for l in lines if not re.match(pattern, l)]
        assert len(kept) < len(lines), f"no line matches {pattern!r} in {file}"
        p.write_text("".join(kept))
    return apply


def empty_section(file, title):
    def apply(d):
        p = d / file
        p.write_text(re.sub(r"(^## " + re.escape(title) + r"\n).*?(?=^## )", r"\1\nNone.\n\n",
                            p.read_text(), flags=re.M | re.S))
    return apply


def chain(*steps):
    def apply(d):
        for step in steps:
            step(d)
    return apply


GATE_A = "gate-a-decision.md"
GATE_B = "gate-b-review.md"
SLICE = "product-slice.md"
QA = "delivery-evidence.md"
CONTRACT = "outcome-contract.md"
OPTIONS = "option-assessment.md"

# Valid states that must pass with zero issues.
POSITIVE_CASES = [
    ("slice waiting for Gate A", remove(GATE_A, QA, GATE_B)),
    ("Gate A pending on a finished slice",
     chain(remove(QA, GATE_B), edit(GATE_A, "Decision: GO", "Decision: PENDING"),
           edit(GATE_A, "- Name: Product Lead (sample)", "- Name: pending"))),
    ("Gate B waiting for the Product Lead",
     chain(edit(GATE_B, "Decision: CONTINUE", "Decision: PENDING"),
           edit(GATE_B, "- Name: Product Lead (sample)", "- Name: pending"))),
    ("raw numbers beside bands",
     edit(CONTRACT, "| 2 | 1 | 4 | 0.75 | 1.00 |", "| 2 (€20k) | 1 (1 wk) | 4 | 0.75 | 1.00 |")),
    ("QA HOLD with a failure, before Gate B",
     chain(remove(GATE_B), edit(QA, "Verdict: RELEASE", "Verdict: HOLD"),
           edit(QA, "| pass | test_invite_from_checklist |", "| fail | test_invite_from_checklist |"))),
]

# (name, mutation, expected issue code)
NEGATIVE_CASES = [
    # Gates
    ("build without Gate A", remove(GATE_A), "GATE_A_MISSING"),
    ("build after NO-GO", edit(GATE_A, "Decision: GO", "Decision: NO-GO"), "GATE_A_NOT_GO"),
    ("build while Gate A is pending", edit(GATE_A, "Decision: GO", "Decision: PENDING"), "GATE_A_NOT_GO"),
    ("Gate A signed by an agent", edit(GATE_A, "- Name: Product Lead (sample)", "- Name: roadmap-agent"), "GATE_SIGNED_BY_AGENT"),
    ("Gate A file written by an agent", edit(GATE_A, "written_by: human", "written_by: spec-design-agent"), "GATE_SIGNED_BY_AGENT"),
    ("Gate B decided by an agent", edit(GATE_B, "- Name: Product Lead (sample)", "- Name: analytics-agent"), "GATE_SIGNED_BY_AGENT"),
    ("gate decision with no signer", edit(GATE_A, "- Name: Product Lead (sample)", "- Name: pending"), "GATE_UNSIGNED"),
    ("Gate B after a QA HOLD", edit(QA, "Verdict: RELEASE", "Verdict: HOLD"), "GATE_B_AFTER_HOLD"),
    ("unknown decision value", edit(GATE_B, "Decision: CONTINUE", "Decision: MAYBE"), "BAD_DECISION"),
    # Options
    ("chosen option does not exist", edit(OPTIONS, "Chosen: O-1", "Chosen: O-3"), "UNKNOWN_OPTION"),
    ("Gate A names another option", edit(GATE_A, "O-1 Side-panel checklist", "O-2 Guided tour"), "OPTION_MISMATCH"),
    ("wrong option score", edit(OPTIONS, "| 0.5 | 0.50 | Users skip it |", "| 0.5 | 0.90 | Users skip it |"), "SCORE_MISMATCH"),
    # Scoring
    ("score does not match formula", edit(CONTRACT, "| 0.75 | 1.00 |", "| 0.75 | 1.50 |"), "SCORE_MISMATCH"),
    ("backlog not sorted by score",
     edit(CONTRACT, "| 3 | 0.5 | 0.38 | E-1 |", "| 3 | 0.5 | 0.38 | E-1 |\n| 4 | Dark mode | customer-request | 1 | 1 | 5 | 1 | 2.50 | E-2 |"),
     "RANK_ORDER"),
    ("band above 5", edit(CONTRACT, "| 2 | 1 | 4 | 0.75 | 1.00 |", "| 2 | 1 | 6 | 0.75 | 1.00 |"), "BAD_BAND"),
    ("cost 0 and time 0 (no crash)", edit(CONTRACT, "| 4 | 3 | 3 | 0.6 | 0.26 |", "| 0 | 0 | 3 | 0.6 | 0.26 |"), "BAD_BAND"),
    ("confidence above 1", edit(CONTRACT, "| 2 | 2 | 3 | 0.5 | 0.38 |", "| 2 | 2 | 3 | 1.5 | 0.38 |"), "BAD_CONFIDENCE"),
    ("empty backlog", drop_lines(CONTRACT, r"\| [123] \| "), "EMPTY_BACKLOG"),
    ("no guardrails", drop_lines(CONTRACT, r"\| G-1 \|"), "NO_GUARDRAILS"),
    # Traceability
    ("story traces to unknown KPI", edit(SLICE, "- Traces to: KPI-2\n", "- Traces to: KPI-9\n"), "UNKNOWN_KPI"),
    ("story cites unknown evidence", edit(SLICE, "- Evidence: E-2", "- Evidence: E-7"), "UNKNOWN_EVIDENCE"),
    ("story with no KPI trace", edit(SLICE, "- Traces to: KPI-2\n", ""), "STORY_NO_TRACE"),
    ("story with no acceptance criteria",
     edit(SLICE, "  - [ ] Given the checklist is open", "  Given the checklist is open"), "STORY_NO_AC"),
    ("slice with no stories", empty_section(SLICE, "Stories"), "NO_STORIES"),
    ("backlog cites unknown evidence", edit(CONTRACT, "| 0.26 | E-3 |", "| 0.26 | E-8 |"), "UNKNOWN_EVIDENCE"),
    ("story not verified by QA", edit(QA, "| S-2 | Invite sent", "| S-1 | Invite sent"), "STORY_NOT_VERIFIED"),
    ("RELEASE with a failed result",
     edit(QA, "| pass | test_invite_from_checklist |", "| fail | test_invite_from_checklist |"), "RELEASE_WITH_FAILURES"),
    ("RELEASE with a blank result",
     edit(QA, "| pass | test_invite_from_checklist |", "|  | test_invite_from_checklist |"), "RELEASE_WITH_FAILURES"),
    ("KPI not reviewed at Gate B", edit(GATE_B, "| KPI-2 | 38%", "| KPI-3 | 38%"), "KPI_NOT_REVIEWED"),
    ("guardrail not reviewed at Gate B", drop_lines(GATE_B, r"\| G-1 \|"), "GUARDRAIL_NOT_REVIEWED"),
    # Structure
    ("short table row", edit(OPTIONS, "| O-2 | 1 | 1 | 2 | 0.5 | 0.50 | Users skip it |", "| O-2 | 1 | 1 | 2 | 0.5 |"), "SHORT_ROW"),
    ("required section missing", drop_section("evidence-pack.md", "Gaps and open questions"), "MISSING_SECTION"),
    ("placeholder left in", edit(OPTIONS, "The side-panel checklist. It has", "{{option}}. It has"), "PLACEHOLDER"),
    ("upstream file missing", remove(OPTIONS), "MISSING_UPSTREAM"),
    ("no front matter", edit("evidence-pack.md", "---\nartifact: evidence-pack", "artifact: evidence-pack"), "MISSING_FRONT_MATTER"),
]


def run_case(mutate):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / GOLDEN.name
        shutil.copytree(GOLDEN, work)
        mutate(work)
        return ch.check_feature(work)


def metrics_match_gate_b():
    """The golden Gate B actuals must match the last row of the sample metrics."""
    last = list(csv.DictReader(METRICS.open()))[-1]
    review = (GOLDEN / "gate-b-review.md").read_text()
    expected = {
        "KPI-1": f"{float(last['trial_to_paid_pct']):g}%",
        "KPI-2": f"{float(last['invite_by_day3_pct']):g}%",
        "G-1": f"{float(last['day1_tickets_per_100']):g}",
    }
    problems = []
    for key, value in expected.items():
        row = next((l for l in review.splitlines() if l.startswith(f"| {key} |")), "")
        cells = [c.strip() for c in row.strip("|").split("|")]
        actual = cells[3] if key.startswith("KPI") and len(cells) > 3 else (cells[2] if len(cells) > 2 else None)
        if actual != value:
            problems.append(f"{key}: review says {actual}, metrics say {value}")
    return problems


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

    drift = metrics_match_gate_b()
    print(f"{'PASS' if not drift else 'FAIL'}  sample metrics match the golden Gate B review")
    for d in drift:
        print(f"      {d}")
    failures += bool(drift)

    for name, mutate in POSITIVE_CASES:
        try:
            issues = run_case(mutate)
        except Exception as exc:  # a crash is a failure, not a pass
            issues = [ch.Issue("CRASH", "-", repr(exc))]
        failures += bool(issues)
        print(f"{'PASS' if not issues else 'FAIL'}  accepts: {name}" + ("" if not issues else f" (got {[i.code for i in issues]})"))

    for name, mutate, expected in NEGATIVE_CASES:
        try:
            codes = {i.code for i in run_case(mutate)}
        except Exception as exc:
            codes = {f"CRASH: {exc!r}"}
        ok = expected in codes
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'}  catches: {name} -> {expected}" + ("" if ok else f" (got {sorted(codes)})"))

    total = 3 + len(POSITIVE_CASES) + len(NEGATIVE_CASES)
    print(f"\n{total - failures}/{total} eval cases passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
