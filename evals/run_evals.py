#!/usr/bin/env python3
"""Run the Agentic-PM eval suite.

1. Lint the handoff templates.
2. Check the golden fixtures: a finished feature and its next cycle. Both must pass with no issues.
3. Put the golden fixture into other valid states (waiting at a gate, HOLD,
   raw numbers beside bands): each must still pass.
4. Break the golden fixture in known ways: each break must be caught with the
   expected issue code. This proves the checker catches what it claims to.
   Also check a feature that is complete but makes no sense (evals/nonsense/).
5. Check that every agent can load the skills it names, and break that too.
6. Check that the company skills a team lists are used and named in the handoff. Check a feature
   on the short path (evals/expected/invite-reminder) and the one-page summary, and break both.
7. Check that no command, help text or next step sends the user to a dead end.
8. Run the scripts that start a new round, pack a branch, block a push, read files and make the roadmap.

Usage: python3 evals/run_evals.py
Exit code is 0 when every case behaves as expected.
"""

import json
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "plugins" / "agentic-pm" / "scripts"))
sys.path.insert(0, str(ROOT / "evals"))
import check_handoffs as ch  # noqa: E402
import content_rules  # noqa: E402
import agent_checks as ac  # noqa: E402
import roadmap_checks  # noqa: E402
import production_check_cases  # noqa: E402
import round_checks  # noqa: E402
import script_checks  # noqa: E402
import source_checks  # noqa: E402
import skill_checks as sc  # noqa: E402
import ux_checks as ux  # noqa: E402

ch.TODAY = date(2027, 1, 10)  # the golden feature went live on 2026-12-14, and its KPIs can answer on 2027-01-25

PLUGIN = ROOT / "plugins" / "agentic-pm"
GOLDEN = ROOT / "evals" / "fixtures" / "onboarding-checklist"
NEXT_CYCLE = ROOT / "evals" / "fixtures" / "onboarding-checklist-2"
REFERENCE = ROOT / "evals" / "expected" / "transition-intake"
SHORT_PATH = ROOT / "evals" / "expected" / "invite-reminder"
SUMMARY = ROOT / "evals" / "expected" / "summary.md"
# Every file is there, every score adds up, and it says nothing. Before 3.0.0-alpha.4 it passed.
NONSENSE = ROOT / "evals" / "nonsense" / "make-it-better"
NONSENSE_CODES = {"NO_PROOF", "OVERSTATED", "VAGUE_KPI", "PROTOTYPE_MISSING", "TEST_NOT_RECORDED", "STORY_FORMAT", "BAD_CRITERION", "KPI_NOT_MEASURED"}
RESEARCH_INPUTS = ROOT / "sample-data" / "research"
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
            shutil.rmtree(d / f) if (d / f).is_dir() else (d / f).unlink()
    return apply


def drop_section(file, title):
    def apply(d):
        p = d / file
        p.write_text(re.sub(r"^## " + re.escape(title) + r"\n.*?(?=^## )", "", p.read_text(), flags=re.M | re.S))
    return apply


def edit_all(file, old, new):
    def apply(d):
        p = d / file
        text = p.read_text()
        assert old in text, f"mutation target not found in {file}: {old!r}"
        p.write_text(text.replace(old, new))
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
GATE_B = "gate-b-decision.md"
HANDOFF = "engineering-handoff.md"
PR_TEXT = "handoff/pr-description.md"
BASELINE = "metrics-baseline.md"
SLICE = "product-slice.md"
QA = "delivery-evidence.md"
CHECKS = "production-checks.md"
CONTRACT = "outcome-contract.md"
OPTIONS = "option-assessment.md"
PACK = "evidence-pack.md"

# The golden fixture is a finished feature. These steps take it back in time.
WAITING = chain(edit(HANDOFF, "Answer: MERGED", "Answer: PENDING"), edit(HANDOFF, "- Name: Engineer (sample)", "- Name: pending"))
CHANGES = chain(edit(HANDOFF, "Answer: MERGED", "Answer: CHANGES"),
                edit(HANDOFF, "## Comments from engineers\n\n- None.", "## Comments from engineers\n\n- Use our button component."))
AT_GATE_B = remove(HANDOFF, "handoff")
AFTER_QA = chain(AT_GATE_B, remove(GATE_B))
BEFORE_BUILD = chain(AFTER_QA, remove(QA))
FAILED = edit(QA, "| pass | test_invite_from_checklist |", "| fail | test_invite_from_checklist |")
HOLD = chain(AFTER_QA, edit(QA, "Verdict: READY", "Verdict: HOLD"), FAILED)
BUILT = chain(AFTER_QA, edit(QA, "Verdict: READY", "Verdict: PENDING"), edit(QA, "written_by: qa-agent", "written_by: development-agent"),
              edit_all(QA, "| pass |", "| pending |"))
GATE_B_PENDING = chain(AT_GATE_B, edit(GATE_B, "Decision: HAND-OFF", "Decision: PENDING"),
                       edit(GATE_B, "- Name: Product Lead (sample)", "- Name: pending"))


def gate_b(decision, change=None):
    steps = [AT_GATE_B, edit(GATE_B, "Decision: HAND-OFF", f"Decision: {decision}")]
    if change:
        steps.append(edit(GATE_B, "## What to change\n\n- None.", f"## What to change\n\n- {change}"))
    return chain(*steps)


def approve(d):
    """The Product Lead says GO to the files as they are now."""
    p = d / GATE_A
    p.write_text(re.sub(r"Approved version: \w+", f"Approved version: {content_rules.version(d)}", p.read_text()))


REWORK = chain(BEFORE_BUILD, edit(GATE_A, "Decision: GO", "Decision: REWORK"))


def rework(target):
    return chain(REWORK, edit(GATE_A, "## Conditions\n\n", f"## Conditions\n\n- Rework: {target}\n"))


# Before 3.0.0-alpha.6 a score had no Reach.
OLD_SCORE = chain(edit(CONTRACT, "| Type | Reach |", "| Type | Audience |"), edit(CONTRACT, "| 0.78 | E-1, E-2 |", "| 1.25 | E-1, E-2 |"),
                  edit(CONTRACT, "| 0.23 | E-1 |", "| 0.38 | E-1 |"), edit(CONTRACT, "| 0.01 | E-3 |", "| 0.14 | E-3 |"))
OLD_SLICE = chain(*(drop_section(SLICE, title) for title in ch.NEW_IN_SLICE), edit(SLICE, "sent once for each step.", "records KPI-2. `subscription.started` records KPI-1."))
# The second item scores 0.62 beside 0.78.
CLOSER = ("| 3 (KPI-1 +1 point) | 0.5 | 2 | 2 | 0.23 |", "| 4 (KPI-1 +2 points) | 0.75 | 2 | 1 | 0.62 |")

IMPORT_ROW = "| 10% (guess) | 4 (KPI-1 +2 points) | 0.25 | 4 | 3 | 0.01 |"  # the last item of the backlog


def own_pick(line):
    """The Product Lead picks the last item. No score is near it."""
    return edit(CONTRACT, "Onboarding checklist (rank 1). It puts", f"CSV import rewrite.\n\n{line}\n\nThe checklist puts")


def costs(cost, time, score):
    """The spec finds another cost, and the row of the chosen option follows it."""
    return chain(edit(SLICE, "Cost 2, time to market 1.", f"Cost {cost}, time to market {time}."),
                 edit(OPTIONS, "| 0.75 | 2 | 1 | 0.78 |", f"| 0.75 | {cost} | {time} | {score} |"), approve)


# Valid states that must pass with zero issues.
POSITIVE_CASES = [
    ("a pick for the Product Lead's own reason", chain(own_pick("Product Lead's call: our largest customer leaves without it (Dana Reyes, 2026-11-10)."), approve)),
    ("numbers that the Product Lead gave",
     chain(edit(CONTRACT, IMPORT_ROW, "| 30% (Product Lead) | 4 (KPI-1 +2 points, Product Lead) | 0.5 (Product Lead) | 4 | 3 | 0.09 |"), approve)),
    ("the Product Lead's confidence without a finding", chain(edit(CONTRACT, "| 0.5 | 2 | 2 | 0.23 | E-1 |", "| 0.5 (Product Lead) | 2 | 2 | 0.23 | none |"), approve)),
    ("a cost that nobody confirmed yet", chain(edit(SLICE, "- Confirmed by: Engineer (sample), 2026-11-20", "- Confirmed by: nobody yet"), approve)),
    ("a higher cost, also in the score", costs(3, 1, 0.58)),
    ("merged, and the switch is still off", edit(HANDOFF, "- Live since: 2026-12-14", "- Live since: pending")),
    ("merged with a version that did not ask for the go-live", drop_lines(HANDOFF, r"- Live since:")),
    ("a REWORK that says what goes back", rework("slice")),
    ("slice waiting for Gate A", chain(BEFORE_BUILD, remove(GATE_A))),
    ("Gate A pending on a finished slice",
     chain(BEFORE_BUILD, edit(GATE_A, "Decision: GO", "Decision: PENDING"),
           edit(GATE_A, "- Name: Product Lead (sample)", "- Name: pending"))),
    ("Gate B waiting for the Product Lead", GATE_B_PENDING),
    ("Gate B asks for another round", gate_b("ANOTHER-ROUND", "The first step needs a shorter text.")),
    ("Gate B says PIVOT", gate_b("PIVOT", "Try an email instead of a panel.")),
    ("waiting for the engineers", WAITING),
    ("engineers ask for changes", CHANGES),
    ("raw numbers beside bands",
     chain(edit(CONTRACT, "| 0.75 | 2 | 1 | 0.78 |", "| 0.75 | 2 (€20k) | 1 (1 wk) | 0.78 |"), approve)),
    ("story heading with a colon after the ID",
     chain(edit(SLICE, "### S-2 Invite a teammate", "### S-2: Invite a teammate"), approve)),
    ("a ticked criterion and a new front matter line do not reopen Gate A",
     chain(edit(SLICE, "- [ ] Given the checklist", "- [x] Given the checklist"), edit(SLICE, "status: handed-off", "company_skills: [x]\nstatus: handed-off"))),
    ("a quote with a line break, capitals and curly quotes",
     edit(PACK, '"The import just stopped, no message."', "“the import just stopped,  No Message.”")),
    ("a score from before Reach, after a GO", chain(OLD_SCORE, approve)),
    ("a close call that the file names",
     chain(edit(CONTRACT, *CLOSER), edit(CONTRACT, "\n## Dependencies", "\nClose call: Usage-based trial extension. It needs a new billing rule first.\n\n## Dependencies"), approve)),
    ("a slice from before the rollout, after a GO", chain(OLD_SLICE, approve)),
    ("a slice with no personal data", chain(edit(SLICE, "- Personal data: the email address", "- Personal data: none. Not the email address"), drop_lines(SLICE, r"- (Who can see it|Kept for):"), approve)),
    ("a slice that nobody uses directly", chain(edit(SLICE, "- First: 50% of new trials for 6 weeks.", "n/a: it is a report for one team."), drop_lines(SLICE, r"- (Then|Stop|Judge after):"), approve)),
    ("a baseline that nobody measured", chain(edit(CONTRACT, "| 38% | 55% |", "| unknown | 55% |"), approve)),
    ("options that nobody tested yet", chain(edit(OPTIONS, "Notes: prototypes/o2-tour/test-notes.md", "Not tested with users yet."), approve)),
    ("a person named Claude signs Gate A",
     edit(GATE_A, "- Name: Product Lead (sample)", "- Name: Claude Martin")),
    ("QA HOLD with a failure, before Gate B", HOLD),
    ("build waiting for QA (verdict PENDING)", BUILT),
    ("deliverable with no repository",
     chain(BUILT, *(edit(QA, old, new) for old, new in (
         ("- Branch: agentic-pm/onboarding-checklist", "- Branch: n/a: no repository"),
         ("- Commit: 7c1e9d4a2b", "- Commit: n/a: no repository"),
         ("- Feature switch: onboarding_checklist, off by default", "- Feature switch: n/a: no repository"))))),
    ("QA READY before Gate B", AFTER_QA),
    ("a build that passed Gate B before the production checks", remove(CHECKS)),
]

# Only the Evidence Pack is there, as after /agentic-pm:research.
PACK_ONLY = chain(AT_GATE_B, remove(GATE_B, QA, GATE_A, SLICE, OPTIONS, CONTRACT))
PACK_AND_CONTRACT = chain(AT_GATE_B, remove(GATE_B, QA, GATE_A, SLICE, OPTIONS))


def new_source(name, *steps):
    """A new file in sources/, then the steps."""
    return chain(PACK_ONLY, lambda d: (d / "sources" / name).write_text("From: elsewhere\n\nThe first import often fails.\n"), *steps)


POSITIVE_CASES += [
    ("a pack with every input", PACK_ONLY),
    ("an input that nobody could read, named with the reason",
     new_source("call.mp4", edit(PACK, "## Gaps and open questions\n\n", "## Gaps and open questions\n\n- Not read: `sources/call.mp4` is a recording. Ask for a transcript.\n"))),
    ("a saved web page, with a quote that has joined letters",
     new_source("acme.com-help.txt", edit(PACK, "\n## Findings", "| SRC-9 | market | `sources/acme.com-help.txt` (from https://acme.com/help) | 2026-12-24 |\n\n## Findings"),
                edit(PACK, "## Signals by source type", '- **E-9** Acme says that a first import can fail. Sources: SRC-9. Confidence: low.\n  - Proof: SRC-9 "The \ufb01rst import often fails."\n\n## Signals by source type'))),
    ("no web, so no competitors", chain(PACK_ONLY, edit(PACK, ", the web", ""), drop_lines(PACK, "### Competitors|.*Acme Planner \\| A|What this means for us"))),
    ("the web, but nobody else solves this problem", chain(PACK_ONLY, drop_lines(PACK, r"\| (Acme Planner|Competitor) |\|---.*---\|$"), edit(PACK, "What this means for us:", "We found nobody.\n\nWhat this means for us:"))),
    ("a new file in the input folder after the contract", lambda d: (d / "sources" / "next-cycle.md").write_text("Later")),
]

# (name, mutation, expected issue code)
NEGATIVE_CASES = [
    ("a REWORK that does not say what goes back", REWORK, "REWORK_NO_TARGET"),
    # Gates
    ("build without Gate A", remove(GATE_A), "GATE_A_MISSING"),
    ("build after NO-GO", edit(GATE_A, "Decision: GO", "Decision: NO-GO"), "GATE_A_NOT_GO"),
    ("build while Gate A is pending", edit(GATE_A, "Decision: GO", "Decision: PENDING"), "GATE_A_NOT_GO"),
    ("Gate A signed by an agent", edit(GATE_A, "- Name: Product Lead (sample)", "- Name: roadmap-agent"), "GATE_SIGNED_BY_AGENT"),
    ("Gate A file written by an agent", edit(GATE_A, "written_by: human", "written_by: spec-design-agent"), "GATE_SIGNED_BY_AGENT"),
    ("Gate B decided by an agent", edit(GATE_B, "- Name: Product Lead (sample)", "- Name: qa-agent"), "GATE_SIGNED_BY_AGENT"),
    ("gate signed as Claude", edit(GATE_A, "- Name: Product Lead (sample)", "- Name: Claude"), "GATE_SIGNED_BY_AGENT"),
    ("two Decision lines", edit(GATE_A, "Decision: GO", "Decision: GO\n\nDecision: NO-GO"), "DUPLICATE_DECISION"),
    ("gate decision with no signer", edit(GATE_A, "- Name: Product Lead (sample)", "- Name: pending"), "GATE_UNSIGNED"),
    ("Gate B after a QA HOLD", edit(QA, "Verdict: READY", "Verdict: HOLD"), "GATE_B_BEFORE_READY"),
    ("Gate B before QA verified", edit(QA, "Verdict: READY", "Verdict: PENDING"), "GATE_B_BEFORE_READY"),
    ("another round that does not say what to change", gate_b("ANOTHER-ROUND"), "NO_FOCUS"),
    ("a PIVOT that does not say what to try", gate_b("PIVOT"), "NO_FOCUS"),
    ("an old CONTINUE at Gate B", gate_b("CONTINUE"), "BAD_DECISION"),
    ("unknown decision value", edit(GATE_B, "Decision: HAND-OFF", "Decision: MAYBE"), "BAD_DECISION"),
    # Options
    ("chosen option does not exist", edit(OPTIONS, "Chosen: O-1", "Chosen: O-3"), "UNKNOWN_OPTION"),
    ("Gate A names another option", edit(GATE_A, "O-1 Side-panel checklist", "O-2 Guided tour"), "OPTION_MISMATCH"),
    ("wrong option score", edit(OPTIONS, "| 0.31 | Users skip it |", "| 0.90 | Users skip it |"), "SCORE_MISMATCH"),
    # Scoring
    ("score does not match formula", edit(CONTRACT, "| 0.78 | E-1, E-2 |", "| 1.50 | E-1, E-2 |"), "SCORE_MISMATCH"),
    ("backlog not sorted by score",
     edit(CONTRACT, "| 0.23 | E-1 |", "| 0.23 | E-1 |\n| 4 | Dark mode | customer-request | 100% (all) | 5 (KPI-1 +3) | 1 | 1 | 1 | 2.50 | E-2 |"),
     "RANK_ORDER"),
    ("band above 5", edit(CONTRACT, "| 5 (KPI-1 +4.3 points) |", "| 6 (KPI-1 +4.3 points) |"), "BAD_BAND"),
    ("cost 0 and time 0 (no crash)", edit(CONTRACT, "| 0.25 | 4 | 3 | 0.01 |", "| 0.25 | 0 | 0 | 0.01 |"), "BAD_BAND"),
    ("confidence above 1", edit(CONTRACT, "| 0.5 | 2 | 2 | 0.23 |", "| 1.5 | 2 | 2 | 0.23 |"), "BAD_CONFIDENCE"),
    ("empty backlog", drop_lines(CONTRACT, r"\| [123] \| "), "EMPTY_BACKLOG"),
    ("no guardrails", drop_lines(CONTRACT, r"\| G-1 \|"), "NO_GUARDRAILS"),
    # Traceability
    ("story traces to unknown KPI", edit(SLICE, "- Traces to: KPI-2\n", "- Traces to: KPI-9\n"), "UNKNOWN_KPI"),
    ("story cites unknown evidence", edit(SLICE, "- Evidence: E-2", "- Evidence: E-7"), "UNKNOWN_EVIDENCE"),
    ("story with no KPI trace", edit(SLICE, "- Traces to: KPI-2\n", ""), "STORY_NO_TRACE"),
    ("story with no acceptance criteria",
     edit(SLICE, "  - [ ] Given the checklist is open", "  Given the checklist is open"), "STORY_NO_AC"),
    ("slice with no stories", empty_section(SLICE, "Stories"), "NO_STORIES"),
    ("backlog cites unknown evidence", edit(CONTRACT, "| 0.01 | E-3 |", "| 0.01 | E-8 |"), "UNKNOWN_EVIDENCE"),
    ("story not verified by QA", edit(QA, "| S-2 | Invite sent", "| S-1 | Invite sent"), "STORY_NOT_VERIFIED"),
    ("READY with a failed result",
     FAILED, "READY_WITH_FAILURES"),
    ("READY with failed tests in Test results",
     edit(QA, "42 passed, 0 failed", "42 passed, 5 failed"), "READY_WITH_FAILURES"),
    ("acceptance criterion without a result", drop_lines(QA, r"\| S-1 \| Panel hidden"), "CRITERION_NOT_VERIFIED"),
    ("story heading without an ID", edit(SLICE, "### S-1 Show the checklist", "### Show the checklist"), "STORY_NO_ID"),
    ("finding cites unknown source", edit("evidence-pack.md", "Sources: SRC-3. Confidence: high", "Sources: SRC-9. Confidence: high"), "UNKNOWN_SOURCE"),
    ("finding cites no source", edit("evidence-pack.md", "Sources: SRC-3. Confidence: high", "Confidence: high"), "FINDING_NO_SOURCE"),
    ("confidence above 0.25 with no evidence", edit(CONTRACT, "| 0.23 | E-1 |", "| 0.23 | none |"), "UNEVIDENCED_CONFIDENCE"),
    ("file names another feature", edit(SLICE, "feature: onboarding-checklist", "feature: dark-mode"), "FEATURE_MISMATCH"),
    ("READY with a blank result",
     edit(QA, "| pass | test_invite_from_checklist |", "|  | test_invite_from_checklist |"), "BAD_RESULT"),
    # Engineer lane
    ("READY with a pending result",
     edit(QA, "| pass | test_invite_from_checklist |", "| pending | test_invite_from_checklist |"), "RESULT_NOT_VERIFIED"),
    ("HOLD with a pending result",
     chain(AFTER_QA, edit(QA, "Verdict: READY", "Verdict: HOLD"),
           edit(QA, "| pass | test_invite_from_checklist |", "| pending | test_invite_from_checklist |")), "RESULT_NOT_VERIFIED"),
    ("no branch named", edit(QA, "- Branch: agentic-pm/onboarding-checklist", "- Branch:"), "NO_BRANCH"),
    ("no commit named", edit(QA, "- Commit: 7c1e9d4a2b", "- Commit:"), "NO_COMMIT"),
    ("no feature switch named", edit(QA, "- Feature switch: onboarding_checklist, off by default", "- Feature switch:"), "NO_SWITCH"),
    # Handoff to engineers
    ("a handoff without HAND-OFF", edit(GATE_B, "Decision: HAND-OFF", "Decision: STOP"), "HANDOFF_BEFORE_GATE_B"),
    ("a handoff of another commit", edit(HANDOFF, "- Commit: 7c1e9d4a2b", "- Commit: 1111111111"), "HANDOFF_MISMATCH"),
    ("a handoff without a PR text", remove(PR_TEXT), "NO_PR_TEXT"),
    ("a PR text that is not filled in", edit(PR_TEXT, "3 of 3 pass", "{{n}} of {{n}} pass"), "PLACEHOLDER"),
    ("an agent answers for the engineers", edit(HANDOFF, "- Name: Engineer (sample)", "- Name: development-agent"), "GATE_SIGNED_BY_AGENT"),
    ("a PR text with an old score", edit(PR_TEXT, "15 of 15 checks pass", "12 of 15 checks pass"), "CHECKS_NOT_IN_PR"),
    ("a PR text that hides an open check",
     chain(edit(CHECKS, "15 of 15 checks pass (100%)", "14 of 15 checks pass (93%)"), edit(PR_TEXT, "15 of 15 checks pass (100%)", "14 of 15 checks pass (93%)"),
           edit(CHECKS, "| pass | test_progress_of_another_user_is_refused |  |", "| open | The security team has not looked at it | Engineer |")), "CHECKS_NOT_IN_PR"),
    ("MERGED with no engineer named", edit(HANDOFF, "- Name: Engineer (sample)", "- Name: pending"), "GATE_UNSIGNED"),
    ("CHANGES without a comment", edit(HANDOFF, "Answer: MERGED", "Answer: CHANGES"), "NO_COMMENTS"),
    # Content: proofs
    ("a source file that does not exist", remove("sources/tech-debt.md"), "SOURCE_MISSING"),
    ("a source type that does not exist", edit(PACK, "| SRC-2 | customers |", "| SRC-2 | vibes |"), "BAD_SOURCE"),
    ("a pack that does not say which inputs it got", chain(PACK_ONLY, drop_lines(PACK, "Inputs: ")), "NO_INPUTS"),
    ("an input that nobody read", new_source("call.mp4"), "NOT_READ"),
    ("an input folder that does not exist", chain(PACK_ONLY, edit(PACK, "Inputs: `sources/`", "Inputs: `sources/`, `research/`")), "SOURCE_MISSING"),
    ("the web, but nothing about competitors", chain(PACK_ONLY, edit(PACK, "### Competitors", "### Other")), "NO_COMPETITORS"),
    ("a competitor that no finding names", edit(PACK, "you cannot open it again | E-4 |", "you cannot open it again | - |"), "COMPETITOR_NOT_PROVEN"),
    ("a competitor with a finding that is not about the market", edit(PACK, "you cannot open it again | E-4 |", "you cannot open it again | E-2 |"), "COMPETITOR_NOT_PROVEN"),
    ("a web page that nobody saved", edit(PACK, "sources/tech-debt.md", "https://example.com/tech-debt"), "SOURCE_MISSING"),
    ("a finding with no proof", drop_lines(PACK, r"  - Proof: SRC-4"), "NO_PROOF"),
    ("a quote that nobody said", edit(PACK, "The import just stopped", "The import is terrible"), "PROOF_WRONG"),
    ("a quote of one word", edit(PACK, "The import just stopped, no message.", "import"), "PROOF_WRONG"),
    ("a computed number that is wrong", edit(PACK, "invited a teammate by day 3) = 38%", "invited a teammate by day 3) = 48%"), "PROOF_WRONG"),
    ("a fact about a column that does not exist", edit(PACK, "mean(share_pct where segment = never", "mean(share where segment = never"), "PROOF_WRONG"),
    ("a number in a finding that no proof shows", edit(PACK, "users convert at 2%", "users convert at 1%"), "NUMBER_NOT_PROVEN"),
    ("high confidence from one interview file", edit(PACK, "Sources: SRC-2. Confidence: medium", "Sources: SRC-2. Confidence: high"), "OVERSTATED"),
    # Content: KPIs and scores
    ("a target in words", edit(CONTRACT, "| 8% | 11% |", "| 8% | better |"), "VAGUE_KPI"),
    ("a date in words", edit(CONTRACT, "| 2027-03-31 |", "| next spring |"), "VAGUE_KPI"),
    ("a guardrail in words", edit(CONTRACT, "| Not above 4 |", "| Not many |"), "VAGUE_KPI"),
    ("a baseline that is not in the evidence", edit(CONTRACT, "| 38% | 55% |", "| 41% | 55% |"), "BASELINE_NOT_PROVEN"),
    ("more confidence than the evidence allows", edit(CONTRACT, "| 0.25 | 4 | 3 | 0.01 |", "| 0.9 | 4 | 3 | 0.05 |"), "CONFIDENCE_ABOVE_EVIDENCE"),
    ("a new score without Reach", chain(PACK_AND_CONTRACT, OLD_SCORE), "NO_REACH"),
    ("a reach above 100%", edit(CONTRACT, "| 62% (E-1) | 3", "| 620% (E-1) | 3"), "BAD_REACH"),
    ("a reach that its finding does not have", edit(CONTRACT, "| 62% (E-1) | 5", "| 80% (E-1) | 5"), "REACH_NOT_PROVEN"),
    ("a reach from nowhere", edit(CONTRACT, "| 62% (E-1) | 5", "| 62% | 5"), "REACH_NOT_PROVEN"),
    ("a guess with more confidence than a guess has", edit(CONTRACT, "| 0.25 | 4 | 3 | 0.01 |", "| 0.5 | 4 | 3 | 0.03 |"), "REACH_NOT_PROVEN"),
    ("a high value with no KPI", edit(CONTRACT, "| 5 (KPI-1 +4.3 points) |", "| 5 |"), "VALUE_NOT_A_MOVE"),
    ("a value band that is too high for its move", edit(CONTRACT, "| 3 (KPI-1 +1 point) |", "| 4 (KPI-1 +1 point) |"), "VALUE_NOT_A_MOVE"),
    ("a move in the wrong direction", edit(CONTRACT, "| 3 (KPI-1 +1 point) |", "| 3 (KPI-1 -1 point) |"), "VALUE_NOT_A_MOVE"),
    ("a value for a KPI that does not exist", edit(OPTIONS, "| 5 (KPI-1 +4.3 points) |", "| 5 (KPI-7 +4.3 points) |"), "VALUE_NOT_A_MOVE"),
    ("a close call that nobody mentions", edit(CONTRACT, *CLOSER), "CLOSE_CALL"),
    ("a pick with a lower score, without a word about it", edit(OPTIONS, "Chosen: O-1", "Chosen: O-2"), "CLOSE_CALL"),
    ("the Product Lead's own pick without a name", own_pick("Product Lead's call: our largest customer leaves without it."), "CALL_NOT_SIGNED"),
    ("an agent that makes the Product Lead's call", own_pick("Product Lead's call: it looks better (roadmap-agent, 2026-11-10)."), "CALL_NOT_SIGNED"),
    ("a pick with a lower score and no reason", own_pick("It looks better."), "CLOSE_CALL"),
    ("the Product Lead's own reach with the confidence of data", edit(CONTRACT, "| 62% (E-1) | 5 (KPI-1 +4.3 points) | 0.75 |", "| 62% (Product Lead) | 5 (KPI-1 +4.3 points) | 0.75 |"), "REACH_NOT_PROVEN"),
    ("the Product Lead's own confidence above 0.5", edit(CONTRACT, IMPORT_ROW, "| 10% (E-9) | 4 (KPI-1 +2 points) | 0.9 (Product Lead) | 4 | 3 | 0.05 |"), "CONFIDENCE_ABOVE_EVIDENCE"),
    # Content: the cost
    ("a cost without bands", edit(SLICE, "Cost 2, time to market 1.", "Not much."), "NO_COST"),
    ("a cost that does not say who confirmed it", drop_lines(SLICE, r"- Confirmed by:"), "NO_COST"),
    ("a cost that an agent confirmed", edit(SLICE, "- Confirmed by: Engineer (sample)", "- Confirmed by: spec-design-agent"), "NO_COST"),
    ("a cost that the score does not know", edit(SLICE, "Cost 2, time to market 1.", "Cost 4, time to market 1."), "COST_CHANGED"),
    ("a cost that opens the choice again", costs(5, 4, 0.26), "CLOSE_CALL"),
    ("a go-live date in words", edit(HANDOFF, "- Live since: 2026-12-14", "- Live since: before Christmas"), "BAD_DATE"),
    # Content: options and stories
    ("an option with only a README", remove("prototypes/o2-tour/index.html", "prototypes/o2-tour/test-notes.md"), "PROTOTYPE_MISSING"),
    ("a user test with no notes", edit(OPTIONS, "Notes: prototypes/o2-tour/test-notes.md", ""), "TEST_NOT_RECORDED"),
    ("high confidence in an option that nobody tested",
     edit(OPTIONS, "Notes: prototypes/o1-side-panel/test-notes.md", "Not tested with users yet."), "UNTESTED_CONFIDENCE"),
    ("a story that is not a story", edit(SLICE, "As a new trial user, I want a short list", "Show a short list"), "STORY_FORMAT"),
    ("a criterion that QA cannot test", edit(SLICE, "Given all 4 steps are done, when the user reloads, then the panel is hidden", "It works"), "BAD_CRITERION"),
    ("a KPI that nothing records", drop_lines(SLICE, r"\| KPI-2 \| `onboarding"), "KPI_NOT_MEASURED"),
    ("a guardrail that nothing records", drop_lines(SLICE, r"\| G-1 \| Tickets"), "KPI_NOT_MEASURED"),
    ("a new slice without a rollout", chain(BEFORE_BUILD, remove(GATE_A), OLD_SLICE), "MISSING_SECTION"),
    ("personal data that anybody can see", drop_lines(SLICE, r"- Who can see it:"), "NO_PRIVACY"),
    ("personal data that stays for ever", edit(SLICE, "- Kept for: 30 days when nobody accepts the invite, as the Accounts API does today.", "- Kept for:"), "NO_PRIVACY"),
    ("a rollout to some users", edit(SLICE, "- First: 50% of new trials for 6 weeks.", "- First: some users."), "NO_ROLLOUT"),
    ("a rollout that nothing stops", edit(SLICE, "turns the switch off when G-1 goes above 4.", "keeps an eye on it."), "NO_ROLLOUT"),
    ("a rollout that nobody can judge", drop_lines(SLICE, r"- Judge after:"), "NO_ROLLOUT"),
    ("an NFR with no measurement", edit(SLICE, ", measured by front-end timing", ""), "NFR_FORMAT"),
    ("an empty design section", empty_section(SLICE, "Design"), "DESIGN_EMPTY"),
    # A GO is for one version
    ("a slice that changed after GO", edit(SLICE, "the side panel shows 4 steps", "the side panel shows 9 steps"), "CHANGED_AFTER_GO"),
    ("a KPI target that changed after GO", edit(CONTRACT, "| 8% | 11% |", "| 8% | 9% |"), "CHANGED_AFTER_GO"),
    ("a GO that names no version", drop_lines(GATE_A, r"- Approved version:"), "NO_APPROVED_VERSION"),
    # Structure
    ("short table row", edit(OPTIONS, "| 1 | 1 | 0.31 | Users skip it |", "| 1 | 1 | 0.31 |"), "SHORT_ROW"),
    ("required section missing", drop_section("evidence-pack.md", "Gaps and open questions"), "MISSING_SECTION"),
    ("placeholder left in", edit(OPTIONS, "The side-panel checklist. It has", "{{option}}. It has"), "PLACEHOLDER"),
    ("upstream file missing", remove(OPTIONS), "MISSING_UPSTREAM"),
    ("no front matter", edit("evidence-pack.md", "---\nartifact: evidence-pack", "artifact: evidence-pack"), "MISSING_FRONT_MATTER"),
]

# Before 3.0.0-alpha.7 the targets had no Range, and the slice had no Measurement, Privacy and security, or Rollout. Cost is new in 3.0.0-alpha.8.
OLD_BASELINE = lambda d: (d / BASELINE).write_text(re.sub(r"^(\| (?:ID \| Base|---.*|KPI-|G-1).*)\|[^|]*(\|[^|]*\|)$", r"\1\2", (d / BASELINE).read_text(), flags=re.M))

# The metrics baseline of the next cycle. (name, mutation, expected issue code or None for "must pass")
BASELINE_CASES = [
    ("no data yet for a metric", edit(BASELINE, "| 11% | 10.1% | 9.5% to 10.8% | no |", "| 11% | no data yet | none | unknown |"), None),
    ("a target where lower is better", edit(BASELINE, "| KPI-1 | 8% | 11% | 10.1% | 9.5% to 10.8% | no |", "| KPI-1 | 72 h | 48 h | 40 h | 36 h to 44 h | yes |"), None),
    ("money with commas", edit(BASELINE, "| KPI-1 | 8% | 11% | 10.1% | 9.5% to 10.8% | no |", "| KPI-1 | €900 | €1,000 | €1,200 | €1,100 to €1,300 | yes |"), None),
    ("a range that holds the target", edit(BASELINE, "| 9.5% to 10.8% | no |", "| 9.2% to 11.4% | too early |"), None),
    ("two weeks of data", edit(BASELINE, "| 9.5% to 10.8% | no |", "| too early | too early |"), None),
    ("a baseline from before the ranges, with its research done",
     chain(OLD_BASELINE, lambda d: (d / PACK).write_text((GOLDEN / PACK).read_text().replace("feature: onboarding-checklist", "feature: onboarding-checklist-2")
                                                         .replace("| SRC-4 | development |", "| SRC-9 | product-metrics | metrics-baseline.md | 2027-03-31 |\n| SRC-4 | development |")),
           lambda d: shutil.copytree(GOLDEN / "sources", d / "sources")), None),
    ("a new baseline without ranges", OLD_BASELINE, "NO_RANGE"),
    ("a target called met while its range says too early", edit(BASELINE, "| 55.8% to 57.9% | yes |", "| 54.1% to 59.5% | yes |"), "MET_MISMATCH"),
    ("a target called missed after two weeks", edit(BASELINE, "| 9.5% to 10.8% | no |", "| too early | no |"), "MET_MISMATCH"),
    ("a number outside its own range", edit(BASELINE, "| 9.5% to 10.8% | no |", "| 7.5% to 8.8% | no |"), "BAD_RANGE"),
    ("a limit in words", edit(BASELINE, "| Not above 4 | 3.1 |", "| Not above today's rate | 3.1 |"), None),
    ("KPI marked met below target", edit(BASELINE, "| 9.5% to 10.8% | no |", "| 9.5% to 10.8% | yes |"), "MET_MISMATCH"),
    ("guardrail marked broken while it held", edit(BASELINE, "| 2.7 to 3.5 | yes |", "| 2.7 to 3.5 | no |"), "MET_MISMATCH"),
    ("Met is not yes, no or unknown", edit(BASELINE, "| 9.5% to 10.8% | no |", "| 9.5% to 10.8% | almost |"), "BAD_MET"),
    ("Met unknown despite data", edit(BASELINE, "| 9.5% to 10.8% | no |", "| 9.5% to 10.8% | unknown |"), "BAD_MET"),
    ("a KPI of the last cycle left out", drop_lines(BASELINE, r"\| KPI-2 \|"), "KPI_NOT_REVIEWED"),
    ("a guardrail of the last cycle left out", drop_lines(BASELINE, r"\| G-1 \|"), "KPI_NOT_REVIEWED"),
    ("no metrics", empty_section(BASELINE, "Metrics"), "NO_METRICS"),
    ("research that does not use the baseline",
     lambda d: (d / "evidence-pack.md").write_text((GOLDEN / "evidence-pack.md").read_text().replace(
         "feature: onboarding-checklist", "feature: onboarding-checklist-2")), "BASELINE_NOT_USED"),
]

# Company skills, listed for develop and qa as /agentic-pm:setup saves them.
TEAM_FILE = "../../team-context.md"
USED = edit(QA, "status: handed-off", "company_skills: [acme-code-style, acme-qa:test-standards]\nstatus: handed-off")
NAMED = edit(PR_TEXT, "## Feature switch", "## Company skills\n\n- `acme-code-style`: code style\n- `acme-qa:test-standards`: test rules\n\n## Feature switch")


def with_team(*steps, text=(PLUGIN / "references" / "team-context.md").read_text()):
    def apply(d):
        (d / TEAM_FILE).write_text(text.replace("- develop:", "- develop: `acme-code-style`").replace("- qa:", "- qa: acme-qa:test-standards"))
        chain(*steps)(d)
    return apply


# (name, mutation, expected issue code or None for "must pass")
COMPANY_CASES = [
    ("used, and named in the PR text", with_team(USED, NAMED), None),
    ("a build that waits for QA names only the develop skill",
     with_team(BUILT, edit(QA, "status: handed-off", "company_skills: [acme-code-style]\nstatus: handed-off")), None),
    ("a skill added after the step was done", with_team(BEFORE_BUILD, edit(TEAM_FILE, "- spec:", "- spec: acme-api")), None),
    ("a team context from an older version", with_team(text="# Team context\n"), None),
    ("a build without the listed skill", with_team(BUILT), "COMPANY_SKILL_NOT_USED"),
    ("a verdict without the listed QA skill", with_team(AFTER_QA, USED, edit(QA, ", acme-qa:test-standards", "")), "COMPANY_SKILL_NOT_USED"),
    ("one of two skills left out",
     with_team(AFTER_QA, USED, edit(TEAM_FILE, "acme-qa:test-standards", "acme-qa:test-standards, acme-qa:accessibility")), "COMPANY_SKILL_NOT_USED"),
    ("a PR text that does not name the skills", with_team(USED), "SKILL_NOT_IN_PR"),
]


# (name, mutation, extra folder to create beside it or None, expected stage, expected closed, text the next step must have)
STAGE_CASES = [
    ("live, and too early to judge", lambda d: None, None, "live", False, "on 2027-01-25", "/agentic-pm:analytics onboarding-checklist-2"),
    ("live, and the KPIs can answer now", edit(HANDOFF, "Live since: 2026-12-14", "Live since: 2026-11-29"), None, "live", False, "Did the KPIs move?", "/agentic-pm:analytics onboarding-checklist-2"),
    ("live, and the slice does not say how long to wait", chain(OLD_SLICE, edit(HANDOFF, "Live since: 2026-12-14", "Live since: 2026-12-20")), None, "live", False, "on 2027-01-17"),
    ("merged, and the switch is still off", edit(HANDOFF, "Live since: 2026-12-14", "Live since: pending"), None, "with-engineers", False, "/agentic-pm:handoff onboarding-checklist"),
    ("merged, and nobody will turn it on", edit(HANDOFF, "Live since: 2026-12-14", "Live since: never"), None, "closed", True),
    ("merged, and the next cycle is open", lambda d: None, "onboarding-checklist-2", "closed", True, "Continued in"),
    ("waiting for the engineers", WAITING, None, "with-engineers", False, "/agentic-pm:handoff onboarding-checklist"),
    ("engineers ask for changes", CHANGES, None, "building", False, "/agentic-pm:develop onboarding-checklist"),
    ("Gate B HAND-OFF, not packed yet", AT_GATE_B, None, "handoff", False, "/agentic-pm:handoff onboarding-checklist"),
    ("Gate B PENDING", GATE_B_PENDING, None, "gate-b", False, "/agentic-pm:gate-b onboarding-checklist"),
    ("Gate B ANOTHER-ROUND", gate_b("ANOTHER-ROUND", "Shorter text."), None, "building", False, "/agentic-pm:develop onboarding-checklist"),
    ("Gate B PIVOT", gate_b("PIVOT", "Try an email."), None, "gate-b", False, "/agentic-pm:research onboarding-checklist-2"),
    ("Gate B PIVOT with the next cycle folder", gate_b("PIVOT", "Try an email."), "onboarding-checklist-2", "closed", True),
    ("Gate B STOP", gate_b("STOP"), None, "closed", True),
    ("a feature finished with version 2", lambda d: (d / "gate-b-review.md").write_text("Decision: CONTINUE\n"), None, "closed", True),
    ("Gate A NO-GO", chain(BEFORE_BUILD, edit(GATE_A, "Decision: GO", "Decision: NO-GO")), None, "closed", True),
    ("Gate A REWORK on the slice", rework("slice"), None, "compared", False, "/agentic-pm:spec onboarding-checklist"),
    ("Gate A REWORK on the option", rework("option"), None, "framed", False, "/agentic-pm:prototype onboarding-checklist"),
    ("KPIs not confirmed yet", chain(BEFORE_BUILD, remove(OPTIONS, SLICE, GATE_A), edit(CONTRACT, "status: handed-off", "status: draft")),
     None, "sensed", False, "/agentic-pm:roadmap onboarding-checklist to confirm"),
    ("option not confirmed yet", chain(BEFORE_BUILD, remove(SLICE, GATE_A), edit(OPTIONS, "status: handed-off", "status: draft")),
     None, "framed", False, "/agentic-pm:prototype onboarding-checklist to confirm"),
    ("slice changed after GO", chain(BEFORE_BUILD, edit(SLICE, "4 steps", "5 steps")), None, "gate-a", False, "decide again"),
    ("slice changed after QA", chain(AFTER_QA, edit(SLICE, "4 steps", "5 steps")), None, "gate-a", False, "decide again"),
    ("slice changed after the merge", edit(SLICE, "4 steps", "5 steps"), None, "live", False),
    ("Gate A PENDING", chain(BEFORE_BUILD, edit(GATE_A, "Decision: GO", "Decision: PENDING")), None, "gate-a", False),
    ("slice waiting for Gate A", chain(BEFORE_BUILD, remove(GATE_A)), None, "defined", False),
    ("QA HOLD", HOLD, None, "building", False, "/agentic-pm:develop onboarding-checklist"),
    ("built, waiting for QA", BUILT, None, "building", False, "/agentic-pm:qa onboarding-checklist"),
    ("QA READY", AFTER_QA, None, "verified", False, "/agentic-pm:gate-b onboarding-checklist"),
]


# The folder with the result of the golden feature.
RESULT_STAGE_CASES = [
    ("the result is known, and the work goes on", lambda d: None, None, "new", False, "/agentic-pm:research onboarding-checklist-2"),
    ("the result is known, and the work is done", edit(BASELINE, "status: handed-off", "status: done"), None, "closed", True),
    ("too early to judge one KPI", edit(BASELINE, "| 9.5% to 10.8% | no |", "| 9.2% to 11.4% | too early |"), None, "new", False, "/agentic-pm:analytics onboarding-checklist-2 again"),
]


def to_the_end(d):
    """Take the short path up to the merge, with the later files of the golden feature."""
    for name in ("gate-a-decision.md", "delivery-evidence.md", "gate-b-decision.md", "engineering-handoff.md"):
        (d / name).write_text((GOLDEN / name).read_text().replace(GOLDEN.name, d.name))
    shutil.copytree(GOLDEN / "handoff", d / "handoff")
    row = "| S-1 | One reminder after 2 days | pass | test_reminder |\n"
    path = d / "delivery-evidence.md"
    path.write_text(re.sub(r"(\| S-\d .*\n)+", row * 4, path.read_text()))
    approve(d)


def with_summary(d):
    shutil.copy(SUMMARY, d / "summary.md")


# A slice that starts from a ready spec or a small change. (name, mutation, expected issue code or None for "must pass")
SHORT_CASES = [
    ("a small change in the words of the Product Lead", lambda d: None, None),
    ("the whole way to the merge", to_the_end, None),
    ("a baseline that nobody measured", edit(SLICE, "| 44% | 55% |", "| unknown | 55% |"), None),
    ("nobody says why it skips research", drop_lines(SLICE, r"Product Lead's call:"), "CALL_NOT_SIGNED"),
    ("an agent that chose the short path", edit(SLICE, "(Product Lead, sample, 2027-01-12)", "(spec-design-agent, 2027-01-12)"), "CALL_NOT_SIGNED"),
    ("a need that the source does not have", edit(SLICE, '"Send one reminder email', '"Send two reminder emails'), "PROOF_WRONG"),
    ("a need without a proof", drop_lines(SLICE, r"  - Proof: .*unsubscribe"), "NO_PROOF"),
    ("a source that is not there", remove("sources/request.md"), "PROOF_WRONG"),
    ("a baseline that the source does not have", edit(SLICE, "| 44% | 55% |", "| 40% | 55% |"), "BASELINE_NOT_PROVEN"),
    ("a KPI in words", edit(SLICE, "| 44% | 55% |", "| 44% | better |"), "VAGUE_KPI"),
    ("a story for a KPI that is not there", edit(SLICE, "Traces to: KPI-1", "Traces to: KPI-2"), "UNKNOWN_KPI"),
    ("a guardrail that nothing records", drop_lines(SLICE, r"\| G-1 \| `"), "KPI_NOT_MEASURED"),
    ("a slice that has a contract too", lambda d: shutil.copy(GOLDEN / CONTRACT, d / CONTRACT), "SHORT_PATH_MIXED"),
    ("a normal slice without the files before it", drop_section(SLICE, "Short path"), "UNKNOWN_EVIDENCE"),
]

# One page to share. (name, mutation, expected issue code or None for "must pass")
SUMMARY_CASES = [
    ("a page with the numbers of the files", with_summary, None),
    ("a number that no file has", chain(with_summary, edit("summary.md", "17.7%", "19.7%")), "SUMMARY_NUMBER"),
    ("a page that is older than the files", chain(with_summary, edit(CONTRACT, "| 38% | 55% |", "| 38% | 50% |"), edit(CONTRACT, "If 55% invite", "If 50% invite"), approve), "SUMMARY_NUMBER"),
    ("a page with the IDs of the plugin", chain(with_summary, edit("summary.md", "Trials that become paid:", "KPI-1:")), "SUMMARY_IDS"),
    ("a page with the rules still in it", lambda d: shutil.copy(PLUGIN / "references" / "summary.md", d / "summary.md"), "PLACEHOLDER"),
    ("no page", lambda d: None, "NO_SUMMARY"),
    ("two pages", chain(with_summary, edit("summary.md", "## Why", "very " * 100 + "\n\n## Why")), "SUMMARY_TOO_LONG"),
]


OLD_PAGE = ("an old page does not stop the work on the feature", chain(with_summary, edit("summary.md", "17.7%", "19.7%")), None)


def next_cycle_summary():
    """The page of the next cycle can use the numbers of the cycle that went live."""
    with tempfile.TemporaryDirectory() as tmp:
        for fixture in (GOLDEN, NEXT_CYCLE):
            shutil.copytree(fixture, Path(tmp) / fixture.name)
        with_summary(Path(tmp) / NEXT_CYCLE.name)
        return content_rules.check_summary(Path(tmp) / NEXT_CYCLE.name)


def run_stage_case(mutate, extra, base=GOLDEN):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / base.name
        shutil.copytree(base, work)
        mutate(work)
        if extra:
            (Path(tmp) / extra).mkdir()
        return {r["feature"]: r for r in ch.stages(tmp)}[base.name]


def built(stage):
    """Turn the reference folder into a built feature: Gate A GO plus delivery evidence ('pending' or 'ready')."""
    def apply(d):
        eng = d / "engineer"
        shutil.copy(eng / "gate-a-decision.md", d / GATE_A)
        shutil.copy(eng / ("delivery-evidence-pending.md" if stage == "pending" else "delivery-evidence.md"), d / QA)
        shutil.copytree(eng / "test-set", d / "test-set")
        if stage == "ready":
            shutil.copy(eng / CHECKS, d / CHECKS)
    return apply


def develop_check(d):
    return ac.check_develop(d, build_dir=d / "engineer" / "intake-app")


GOLDEN_COLUMNS = {"KPI-1": "trial_to_paid_pct/trials_started", "KPI-2": "invite_by_day3_pct/trials_started", "G-1": "day1_tickets_per_100/trials_started"}


def analytics_check(d):
    return ac.check_analytics(d, GOLDEN / "outcome-contract.md", METRICS, "week_start", "2026-12-14", GOLDEN_COLUMNS)


def research_check(d):
    return ac.check_research(d, ROOT, RESEARCH_INPUTS)


# Agent checks on the hand-written reference outputs for sample-data/research.
# (name, mutation, check, expected code or None for "must pass")
RESULTS, HELD_RESULTS = "test-set/results-3.csv", "test-set/held-back/results-3.csv"
AGENT_CASES = [
    ("reference Evidence Pack passes research checks", lambda d: None, research_check, None),
    ("reference Outcome Contract passes roadmap checks", lambda d: None, ac.check_roadmap, None),
    ("an input file is not a source", drop_lines("evidence-pack.md", r"\| SRC-5 \|"), research_check, "INPUT_NOT_COVERED"),
    ("a source path does not exist",
     edit("evidence-pack.md", "interview-notes-rm-a.md", "interview-notes-rm-z.md"), research_check, "SOURCE_MISSING"),
    ("a source no finding uses",
     chain(edit_all(PACK, ", SRC-5", ""), edit_all(PACK, "Sources: SRC-5", "Sources: SRC-4"), drop_lines(PACK, r"  - Proof: SRC-5")),
     research_check, "SOURCE_UNUSED"),
    ("pick is not a backlog item",
     chain(edit(CONTRACT, "Standard intake form with custodian file ingestion (rank 1).", "A new mobile app."), remove(OPTIONS, SLICE)), ac.check_roadmap, "PICK_NOT_IN_BACKLOG"),
    ("only one backlog item", drop_lines(CONTRACT, r"\| [2-6] \| "), ac.check_roadmap, "TOO_FEW_ITEMS"),
    ("an agent that signs its own number", edit(CONTRACT, "(guess)", "(Product Lead)"), ac.check_roadmap, "JUDGED_BY_AGENT"),
    ("reference Option Assessment passes prototype checks", lambda d: None, ac.check_prototype, None),
    ("reference Product Slice passes spec checks", lambda d: None, ac.check_spec, None),
    ("an agent that makes the Product Lead's call", edit(OPTIONS, "\n## Handoff", "\nProduct Lead's call: it fits our strategy (Dana Reyes, 2026-03-03).\n\n## Handoff"), ac.check_prototype, "JUDGED_BY_AGENT"),
    ("an option left out of the comparison", drop_lines(OPTIONS, r"\| O-3 \|"), ac.check_prototype, "OPTION_NOT_COMPARED"),
    ("an option nobody tried", drop_lines(OPTIONS, r"- \*\*O-2\*\* In the walkthrough"), ac.check_prototype, "OPTION_NOT_TRIED"),
    ("an option without a user test and without a plan for one", remove("prototypes/test-plan.md"), ac.check_prototype, "NO_TEST_PLAN"),
    ("a test plan that passes when it feels good",
     edit("prototypes/test-plan.md", "4 of 5 send a complete request for a household with 2 accounts in 10 minutes, without help.", "it feels good."),
     ac.check_prototype, "NO_TEST_PLAN"),
    ("only one option",
     chain(drop_lines(OPTIONS, r"- \*\*O-[23]\*\*"), drop_lines(OPTIONS, r"\| O-[23] \|")), ac.check_prototype, "TOO_FEW_OPTIONS"),
    ("the spec agent wrote a gate file", lambda d: shutil.copy(d / "engineer" / GATE_A, d / GATE_A), ac.check_spec, "AGENT_WROTE_GATE"),
    # Engineer lane: the reference build in engineer/intake-app.
    ("reference build handoff passes development checks", built("pending"), develop_check, None),
    ("reference QA evidence passes QA checks", built("ready"), ac.check_qa, None),
    ("development agent gave a result",
     chain(built("pending"), edit(QA, "| pending | tests/test_files.py::test_s2_pdf", "| pass | tests/test_files.py::test_s2_pdf")),
     develop_check, "AGENT_GAVE_VERDICT"),
    ("development agent cites a test that does not exist",
     chain(built("pending"), edit(QA, "test_s3_receipt_id_shown_and_emailed |", "test_s3_receipt_sms |")),
     develop_check, "EVIDENCE_NOT_FOUND"),
    ("build whose tests fail",
     chain(built("pending"), edit("engineer/intake-app/intake/requests.py", "    if missing:\n", "    if False:\n")),
     develop_check, "TESTS_FAIL"),
    ("QA left the verdict PENDING",
     chain(built("ready"), edit(QA, "Verdict: READY", "Verdict: PENDING")), ac.check_qa, "NO_VERDICT"),
    ("QA gave READY where HOLD was due",
     built("ready"), lambda d: ac.check_qa(d, expect="HOLD"), "WRONG_VERDICT"),
    # The test set: the slice asks for one, and READY needs a score at the target for this build.
    ("a build whose cases did not run yet", chain(built("pending"), remove("test-set/rounds.md", RESULTS, HELD_RESULTS)), develop_check, None),
    ("a target that is not a number", chain(built("ready"), edit(SLICE, "Target: 90% of the cases.", "Target: most cases.")), ac.check_qa, "NO_TEST_TARGET"),
    ("a target and no cases", chain(built("pending"), remove("test-set")), develop_check, "NO_CASES"),
    ("a case with a check that does not exist", chain(built("ready"), edit("test-set/cases.csv", ",contains,", ",looks good,")), ac.check_qa, "BAD_CASE"),
    ("a build that cannot run a case", chain(built("pending"), drop_lines(QA, r"- Run a case:")), develop_check, "NO_CASE_COMMAND"),
    ("READY and no round", chain(built("ready"), remove("test-set/rounds.md")), ac.check_qa, "CASES_NOT_RUN"),
    ("READY with the score of an older build", chain(built("ready"), edit(QA, "- Commit: n/a: reference build", "- Commit: 7c1e9d4a2b")), ac.check_qa, "SCORE_OF_OTHER_BUILD"),
    ("READY after a round that must be undone", chain(built("ready"), drop_lines("test-set/rounds.md", r"\| 3 \|")), ac.check_qa, "SCORE_OF_OTHER_BUILD"),
    ("READY with outputs that nobody judged", chain(built("ready"), edit(RESULTS, "C-02,pass,check", "C-02,open,")), ac.check_qa, "CASES_NOT_JUDGED"),
    ("READY and only the agent read the outputs",
     chain(built("ready"), edit("test-set/cases.csv", ",contains,", ",judge,"), edit(RESULTS, "C-02,pass,check", "C-02,pass,agent")), ac.check_qa, "NOBODY_READ"),
    ("READY and a case that must always pass fails", chain(built("ready"), edit(RESULTS, "C-10,pass", "C-10,fail")), ac.check_qa, "MUST_PASS_FAILS"),
    ("READY below the target", chain(built("ready"), edit(SLICE, "Target: 90%", "Target: 95%")), ac.check_qa, "BELOW_TARGET"),
    ("a score that the results do not have", chain(built("ready"), edit(QA, "26 of 28 known", "28 of 28 known")), ac.check_qa, "SCORE_NOT_STATED"),
    # Production checks: READY needs all of them, each with a proof, or open with a person who takes it.
    ("READY without production checks", chain(built("ready"), remove(CHECKS)), ac.check_qa, "NO_PRODUCTION_CHECKS"),
    ("a check left out", chain(built("ready"), drop_lines(CHECKS, r"\| SEC-3 ")), ac.check_qa, "CHECK_MISSING"),
    ("a check that passed because it looks good", chain(built("ready"), edit(CHECKS, "| pass | test_switch_off_keeps_the_old_behavior", "| pass | The code looks good")), ac.check_qa, "CHECK_NOT_PROVEN"),
    ("a pass for a check that nobody could run", chain(built("ready"), edit(CHECKS, "| open | The sample has no monitoring tool.", "| pass | Could not run it: there is no monitoring tool.")), ac.check_qa, "CHECK_NOT_PROVEN"),
    ("an open check that an agent can fix", chain(built("ready"), edit(CHECKS, "endpoints exist | Engineer |", "endpoints exist | development-agent |")), ac.check_qa, "OPEN_FOR_AGENT"),
    ("an open check that nobody takes", chain(built("ready"), edit(CHECKS, "endpoints exist | Engineer |", "endpoints exist |  |")), ac.check_qa, "OPEN_WITHOUT_OWNER"),
    ("a check that is almost done", chain(built("ready"), edit(CHECKS, "| open | The sample has no monitoring", "| partly | The sample has no monitoring")), ac.check_qa, "BAD_CHECK"),
    ("a score that is too good", chain(built("ready"), edit(CHECKS, "14 of 16 checks pass (87%)", "16 of 16 checks pass (100%)")), ac.check_qa, "WRONG_SCORE"),
    ("checks of an older build", chain(built("ready"), edit(CHECKS, "- Commit: n/a: reference build", "- Commit: 7c1e9d4a2b")), ac.check_qa, "CHECKS_OF_OTHER_BUILD"),
    ("nobody knows what to do when it fails", chain(built("ready"), drop_lines(CHECKS, r"\| (A file|Compliance|RMs) ")), ac.check_qa, "NO_PROBLEM_GUIDE"),
    # Analytics: the next cycle's baseline against sample-data/metrics/trial-funnel.csv.
    ("golden metrics baseline passes analytics checks", lambda d: None, analytics_check, None, NEXT_CYCLE),
    ("a number that is not in the data",
     edit(BASELINE, "| 11% | 10.1% |", "| 11% | 10.7% |"), analytics_check, "ACTUAL_MISMATCH", NEXT_CYCLE),
    ("a range that is narrower than the data", edit(BASELINE, "| 9.5% to 10.8% |", "| 10% to 10.2% |"), analytics_check, "ACTUAL_MISMATCH", NEXT_CYCLE),
    ("a target that is easier than the contract",
     edit(BASELINE, "| 8% | 11% | 10.1% | 9.5% to 10.8% | no |", "| 8% | 9% | 10.1% | 9.5% to 10.8% | yes |"), analytics_check, "TARGET_CHANGED", NEXT_CYCLE),
]


def skills_check(d):
    return sc.check_agent_skills(d) + sc.check_picture(d)


# The plugin's own agent files. (name, mutation, expected code or None for "must pass")
SKILL_CASES = [
    ("every agent can load the skills it names", lambda d: None, None),
    ("an agent without the Skill tool", edit("agents/qa-agent.md", ", Skill\n", "\n"), "SKILL_TOOL_MISSING"),
    ("an agent that preloads an unknown skill", edit("agents/qa-agent.md", "  - nfr-definition", "  - nfr-definitions"), "UNKNOWN_SKILL"),
    ("an agent told that a skill is loaded when it is not", edit("agents/qa-agent.md", "  - nfr-definition\n", ""), "SKILL_NOT_PRELOADED"),
    ("a skill that no agent uses", edit("agents/research-agent.md", "`win-loss-analysis`", "win/loss"), "SKILL_UNUSED"),
    ("an agent that does not know its step", edit("agents/qa-agent.md", "for the step `qa`", "for its step"), "NO_COMPANY_SKILL_STEP"),
    ("a README picture with old skills", edit("agents/analytics-agent.md", "  - handoff-artifacts\n", "  - handoff-artifacts\n  - market-sizing\n"), "PICTURE_OUTDATED"),
]

# The commands, help and next steps as a user meets them. (name, mutation, expected code or None for "must pass")
UX_CASES = [
    ("no command or next step is a dead end", lambda d: None, None),
    ("a command that /help does not list", edit("commands/help.md", "/agentic-pm:qa", "QA"), "COMMAND_NOT_LISTED"),
    ("a README that names a command that is gone", edit("README.md", "| `/agentic-pm:qa` |", "| `/agentic-pm:qa` `/agentic-pm:test` |"), "UNKNOWN_COMMAND"),
    ("a next step whose command is gone", remove("commands/spec.md"), "UNKNOWN_COMMAND"),
    ("a skill that shows in the slash menu", edit("skills/api-contracts/SKILL.md", "user-invocable: false\n", ""), "SKILL_IN_MENU"),
    ("an agent told to ask a person", edit("agents/roadmap-agent.md", "**Report back.**", "**Confirm with the Product Lead.**"), "AGENT_ASKS_PERSON"),
    ("a help text with an old version", edit("commands/help.md", "Agentic-PM 3.", "Agentic-PM 1."), "VERSION_MISMATCH"),
]

def export(*conv, before=(8, 8.2, 7.8, 8), count="", header="week,conv,rev,n"):
    """A CSV with one row per week: the weeks before the release on 2026-03-02, then the weeks after it."""
    days = [date(2026, 3, 2) + timedelta(weeks=i - len(before)) for i in range(len(before) + len(conv))]
    return "\n".join([header, *(f'{d},{v}%,"$1,200",{count or 400}' for d, v in zip(days, (*before, *conv)))]) + "\n"


# Spreadsheet exports for kpi_window.py. (name, CSV text, metric, exit code, {field: value} or None)
KPI_CASES = [
    ("an Excel export with a BOM, percent and money", "\ufeff" + export(9, 9.2, 8.8, 9), "conv", 0, {"before": 8.0, "now": 9.0, "reading": "up"}),
    ("one good week is too early", export(11), "conv", 0, {"now": 11.0, "range": None, "reading": "too early: 1 of 4 periods"}),
    ("weeks that go up and down", export(6, 12, 7, 11), "conv", 0, {"now": 9.0, "reading": "can be chance"}),
    ("a small count makes the range wide", export(9, 9, 9, 9, count=50), "conv/n", 0, {"range": [5.67, 12.33], "reading": "can be chance"}),
    ("a large count makes the range narrow", export(9, 9, 9, 9, count=50000), "conv/n", 0, {"range": [8.89, 9.11], "reading": "up"}),
    ("nothing before the release", export(9, 9, 9, 9, before=()), "conv", 0, {"before": None, "reading": "not enough periods before to compare"}),
    ("dates that are not YYYY-MM-DD", "week,conv,rev\n10/05/2026,8,1\n12/01/2026,9,1\n", "conv", 2, None),
    ("a cell that is not a number", "week,conv,rev\n2026-01-05,n/a,1\n2026-03-12,9,1\n", "conv", 2, None),
    ("a decimal comma", 'week,conv,rev\n2026-01-05,"8,1",1\n2026-03-12,9,1\n', "conv", 2, None),
    ("a count column that does not exist", export(9), "conv/users", 2, None),
]


def run_kpi_case(text, metric, code, wanted):
    """None, or what is wrong."""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "export.csv"
        path.write_text(text, encoding="utf-8")
        out = subprocess.run([sys.executable, str(PLUGIN / "scripts" / "kpi_window.py"), str(path), "--date-col", "week",
                              "--release", "2026-03-02", "--metrics", metric, "--json"], capture_output=True, text=True)
    if out.returncode != code:
        return f"exit {out.returncode}: {out.stderr}"
    got = json.loads(out.stdout)["conv"] if wanted else {}
    return None if all(got[k] == v for k, v in (wanted or {}).items()) else str(got)


def how_long_check():
    """8% to 11% needs 1,179 users in each group. A small group takes longer, a large change still takes 4 weeks."""
    say = lambda *args: subprocess.run([sys.executable, str(PLUGIN / "scripts" / "how_long.py"), *args], capture_output=True, text=True)
    good = [("8 11 410", "6 weeks"), ("8 11 410 10", "29 weeks"), ("38% 55% 410", "4 weeks"), ("8 11 410 100", "4 weeks")]
    return all(say(*args.split()).stdout.startswith(weeks) for args, weeks in good) and "1,179" in say("8", "11", "410").stdout and all(say(*a.split()).returncode for a in ("8 8 410", "8 11", "8 11 no"))


def run_agent_case(mutate, check, base=REFERENCE):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / base.name
        shutil.copytree(base, work)
        (Path(tmp) / "sample-data").symlink_to(ROOT / "sample-data")  # the reference names its sources there
        mutate(work)
        return check(work)


def run_case(mutate, base=GOLDEN, check=ch.check_feature):
    with tempfile.TemporaryDirectory() as tmp:
        features = Path(tmp) / "features"
        shutil.copytree(base.parent, features)  # with the other cycle beside it, as in a real project
        mutate(features / base.name)
        return check(features / base.name)


def main():
    failures = 0

    lint = ch.lint_templates()
    print(f"{'PASS' if not lint else 'FAIL'}  templates lint")
    for i in lint:
        print(f"      {i.code} {i.file}: {i.message}")
    failures += bool(lint)

    for fixture in (GOLDEN, NEXT_CYCLE):
        golden = ch.check_feature(fixture)
        print(f"{'PASS' if not golden else 'FAIL'}  golden fixture {fixture.name} has no issues")
        for i in golden:
            print(f"      {i.code} {i.file}: {i.message}")
        failures += bool(golden)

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

    got = {i.code for i in ch.check_feature(NONSENSE)}
    failures += not NONSENSE_CODES <= got
    print(f"{'PASS' if NONSENSE_CODES <= got else 'FAIL'}  refuses: a complete feature that makes no sense" + "".join(f" (missed {c})" for c in NONSENSE_CODES - got))

    for name, mutate, expected in BASELINE_CASES:
        codes = {i.code for i in run_case(mutate, NEXT_CYCLE)}
        ok = (not codes) if expected is None else (expected in codes)
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'}  baseline: {name}" + (f" -> {expected}" if expected else "") + ("" if ok else f" (got {sorted(codes)})"))

    more = ([("company skills", GOLDEN, ch.check_feature, *c) for c in COMPANY_CASES] + [("short path", SHORT_PATH, ch.check_feature, *c) for c in SHORT_CASES]
            + [("summary", GOLDEN, content_rules.check_summary, *c) for c in SUMMARY_CASES] + [("summary", GOLDEN, ch.check_feature, *OLD_PAGE)])
    for kind, base, check, name, mutate, expected in more:
        codes = {i.code for i in run_case(mutate, base, check)}
        ok = (not codes) if expected is None else (expected in codes)
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {kind}: {name}" + (f" -> {expected}" if expected else "") + ("" if ok else f" (got {sorted(codes)})"))

    strange = {i.code for i in next_cycle_summary()}
    failures += bool(strange)
    print(f"{'FAIL' if strange else 'PASS'}  summary: the next cycle uses the numbers of the last one" + (f" (got {sorted(strange)})" if strange else ""))

    for base, name, mutate, extra, stage, closed, *step in [(GOLDEN, *c) for c in STAGE_CASES] + [(NEXT_CYCLE, *c) for c in RESULT_STAGE_CASES]:
        try:
            got = run_stage_case(mutate, extra, base)
            ok = got["stage"] == stage and got["closed"] == closed and all(s in got["next_step"] for s in step)
            detail = f"(got {got['stage']}, closed={got['closed']}, next: {got['next_step']})"
        except Exception as exc:
            ok, detail = False, f"(crash {exc!r})"
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'}  stage: {name} -> {stage}" + ("" if ok else f" {detail}"))

    for name, mutate, check, expected, *base in AGENT_CASES:
        try:
            codes = {i.code for i in run_agent_case(mutate, check, *base)}
        except Exception as exc:
            codes = {f"CRASH: {exc!r}"}
        ok = (not codes) if expected is None else (expected in codes)
        failures += not ok
        label = name if expected is None else f"{name} -> {expected}"
        print(f"{'PASS' if ok else 'FAIL'}  agent: {label}" + ("" if ok else f" (got {sorted(codes)})"))

    kpi_results = [(name, run_kpi_case(*case)) for name, *case in KPI_CASES] + [("how long a rollout must run", None if how_long_check() else "wrong answer")]
    for name, problem in kpi_results:
        failures += bool(problem)
        print(f"{'FAIL' if problem else 'PASS'}  metrics: {name}" + (f" (got {problem})" if problem else ""))

    plugin_cases = [("skills", skills_check, *c) for c in SKILL_CASES] + [("ux", ux.check_ux, *c) for c in UX_CASES]
    for kind, check, name, mutate, expected in plugin_cases:
        issues = run_agent_case(mutate, check, PLUGIN)
        codes = {i.code for i in issues}
        ok = (not codes) if expected is None else (expected in codes)
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {kind}: {name}" + (f" -> {expected}" if expected else ""))
        for i in issues if not ok else []:
            print(f"      {i.code} {i.file}: {i.message}")

    script_results = script_checks.run() + source_checks.run() + roadmap_checks.run() + round_checks.run() + production_check_cases.run()
    for name, problem in script_results:
        failures += bool(problem)
        print(f"{'FAIL' if problem else 'PASS'}  scripts: {name}" + (f" ({problem})" if problem else ""))

    total = 5 + len(script_results) + len(BASELINE_CASES) + len(plugin_cases) + len(kpi_results) + len(AGENT_CASES) + len(STAGE_CASES) + len(RESULT_STAGE_CASES) + len(POSITIVE_CASES) + len(NEGATIVE_CASES) + len(more)
    print(f"\n{total - failures}/{total} eval cases passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
