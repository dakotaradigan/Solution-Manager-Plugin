#!/usr/bin/env python3
"""Run the Agentic-PM eval suite.

1. Lint the handoff templates.
2. Check the golden fixtures: a finished feature and its next cycle. Both must pass with no issues.
3. Put the golden fixture into other valid states (waiting at a gate, HOLD,
   raw numbers beside bands): each must still pass.
4. Break the golden fixture in known ways: each break must be caught with the
   expected issue code. This proves the checker catches what it claims to.
5. Check that every agent can load the skills it names, and break that too.
6. Check that the company skills a team requires are used and named in the handoff.
7. Check that no command, help text or next step sends the user to a dead end.
8. Run the scripts that start a new round, pack a branch and block a push.

Usage: python3 evals/run_evals.py
Exit code is 0 when every case behaves as expected.
"""

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "plugins" / "agentic-pm" / "scripts"))
sys.path.insert(0, str(ROOT / "evals"))
import check_handoffs as ch  # noqa: E402
import agent_checks as ac  # noqa: E402
import script_checks  # noqa: E402
import skill_checks as sc  # noqa: E402
import ux_checks as ux  # noqa: E402

PLUGIN = ROOT / "plugins" / "agentic-pm"
GOLDEN = ROOT / "evals" / "fixtures" / "onboarding-checklist"
NEXT_CYCLE = ROOT / "evals" / "fixtures" / "onboarding-checklist-2"
REFERENCE = ROOT / "evals" / "expected" / "transition-intake"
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


def drop_from(file, text):
    """Cut the file at `text`."""
    def apply(d):
        p = d / file
        p.write_text(p.read_text()[:p.read_text().index(text)])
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
CONTRACT = "outcome-contract.md"
OPTIONS = "option-assessment.md"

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


REWORK = chain(BEFORE_BUILD, edit(GATE_A, "Decision: GO", "Decision: REWORK"))


def rework(target):
    return chain(REWORK, edit(GATE_A, "## Conditions\n\n", f"## Conditions\n\n- Rework: {target}\n"))


# Valid states that must pass with zero issues.
POSITIVE_CASES = [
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
     edit(CONTRACT, "| 2 | 1 | 4 | 0.75 | 1.00 |", "| 2 (€20k) | 1 (1 wk) | 4 | 0.75 | 1.00 |")),
    ("story heading with a colon after the ID",
     edit(SLICE, "### S-2 Invite a teammate", "### S-2: Invite a teammate")),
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
    ("READY with a failed result",
     FAILED, "READY_WITH_FAILURES"),
    ("READY with failed tests in Test results",
     edit(QA, "42 passed, 0 failed", "42 passed, 5 failed"), "READY_WITH_FAILURES"),
    ("acceptance criterion without a result", drop_lines(QA, r"\| S-1 \| Panel hidden"), "CRITERION_NOT_VERIFIED"),
    ("story heading without an ID", edit(SLICE, "### S-1 Show the checklist", "### Show the checklist"), "STORY_NO_ID"),
    ("finding cites unknown source", edit("evidence-pack.md", "Sources: SRC-3. Confidence: high", "Sources: SRC-9. Confidence: high"), "UNKNOWN_SOURCE"),
    ("finding cites no source", edit("evidence-pack.md", "Sources: SRC-3. Confidence: high", "Confidence: high"), "FINDING_NO_SOURCE"),
    ("confidence above 0.25 with no evidence", edit(CONTRACT, "| 0.26 | E-3 |", "| 0.26 | none |"), "UNEVIDENCED_CONFIDENCE"),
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
    ("MERGED with no engineer named", edit(HANDOFF, "- Name: Engineer (sample)", "- Name: pending"), "GATE_UNSIGNED"),
    ("CHANGES without a comment", edit(HANDOFF, "Answer: MERGED", "Answer: CHANGES"), "NO_COMMENTS"),
    # Structure
    ("short table row", edit(OPTIONS, "| O-2 | 1 | 1 | 2 | 0.5 | 0.50 | Users skip it |", "| O-2 | 1 | 1 | 2 | 0.5 |"), "SHORT_ROW"),
    ("required section missing", drop_section("evidence-pack.md", "Gaps and open questions"), "MISSING_SECTION"),
    ("placeholder left in", edit(OPTIONS, "The side-panel checklist. It has", "{{option}}. It has"), "PLACEHOLDER"),
    ("upstream file missing", remove(OPTIONS), "MISSING_UPSTREAM"),
    ("no front matter", edit("evidence-pack.md", "---\nartifact: evidence-pack", "artifact: evidence-pack"), "MISSING_FRONT_MATTER"),
]

# The metrics baseline of the next cycle. (name, mutation, expected issue code or None for "must pass")
BASELINE_CASES = [
    ("no data yet for a metric", edit(BASELINE, "| 11% | 10.2% | no |", "| 11% | no data yet | unknown |"), None),
    ("a target where lower is better", edit(BASELINE, "| KPI-1 | 8% | 11% | 10.2% | no |", "| KPI-1 | 72 h | 48 h | 40 h | yes |"), None),
    ("a limit in words", edit(BASELINE, "| Not above 4 | 3.1 | yes |", "| Not above today's rate | 3.1 | yes |"), None),
    ("KPI marked met below target", edit(BASELINE, "| 10.2% | no |", "| 10.2% | yes |"), "MET_MISMATCH"),
    ("guardrail marked broken while it held", edit(BASELINE, "| 3.1 | yes |", "| 3.1 | no |"), "MET_MISMATCH"),
    ("Met is not yes, no or unknown", edit(BASELINE, "| 10.2% | no |", "| 10.2% | almost |"), "BAD_MET"),
    ("Met unknown despite data", edit(BASELINE, "| 10.2% | no |", "| 10.2% | unknown |"), "BAD_MET"),
    ("a KPI of the last cycle left out", drop_lines(BASELINE, r"\| KPI-2 \|"), "KPI_NOT_REVIEWED"),
    ("a guardrail of the last cycle left out", drop_lines(BASELINE, r"\| G-1 \|"), "KPI_NOT_REVIEWED"),
    ("no metrics", empty_section(BASELINE, "Metrics"), "NO_METRICS"),
    ("research that does not use the baseline",
     lambda d: (d / "evidence-pack.md").write_text((GOLDEN / "evidence-pack.md").read_text().replace(
         "feature: onboarding-checklist", "feature: onboarding-checklist-2")), "BASELINE_NOT_USED"),
]

# Company skills. The team requires one for develop and one for qa, as /agentic-pm:setup saves them.
TEAM_FILE = "../../team-context.md"
TEAM_ROWS = """| develop | `acme-code-style` | skill | yes | Code style |
| qa | acme-qa:test-standards | skill | yes | Test rules |
| qa | acme-qa:accessibility | skill | no | Screens |
| analytics | datadog | connector | yes | Product metrics |
"""
USED = edit(QA, "status: handed-off", "company_skills: [acme-code-style, acme-qa:test-standards]\nstatus: handed-off")
NAMED = edit(PR_TEXT, "## Feature switch", "## Company skills\n\n- `acme-code-style`: code style\n- `acme-qa:test-standards`: test rules\n\n## Feature switch")


def with_team(*steps):
    def apply(d):
        (d / TEAM_FILE).write_text((PLUGIN / "references" / "team-context.md").read_text() + TEAM_ROWS)
        chain(*steps)(d)
    return apply


# (name, mutation, expected issue code or None for "must pass")
COMPANY_CASES = [
    ("used, and named in the PR text", with_team(USED, NAMED), None),
    ("a build that waits for QA names only the develop skill",
     with_team(BUILT, edit(QA, "status: handed-off", "company_skills: [acme-code-style]\nstatus: handed-off")), None),
    ("a skill added after the step was done", with_team(BEFORE_BUILD, edit(TEAM_FILE, "| develop |", "| spec |")), None),
    ("a project with an empty table", chain(with_team(), drop_lines(TEAM_FILE, r"\| (develop|qa|analytics) \|")), None),
    ("a team context from an older version", chain(with_team(), drop_from(TEAM_FILE, "## Company skills and connectors")), None),
    ("a build without the required skill", with_team(BUILT), "COMPANY_SKILL_NOT_USED"),
    ("a verdict without the required QA skill",
     with_team(AFTER_QA, USED, edit(QA, ", acme-qa:test-standards", "")), "COMPANY_SKILL_NOT_USED"),
    ("a spec without the required skill",
     with_team(BEFORE_BUILD, remove(GATE_A), edit(TEAM_FILE, "| develop |", "| spec |")), "COMPANY_SKILL_NOT_USED"),
    ("a PR text that does not name the skills", with_team(USED), "SKILL_NOT_IN_PR"),
]


# (name, mutation, extra folder to create beside it or None, expected stage, expected closed, text the next step must have)
STAGE_CASES = [
    ("engineers merged it", lambda d: None, None, "closed", True, "/agentic-pm:analytics onboarding-checklist-2"),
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
    ("Gate A PENDING", chain(BEFORE_BUILD, edit(GATE_A, "Decision: GO", "Decision: PENDING")), None, "gate-a", False),
    ("slice waiting for Gate A", chain(BEFORE_BUILD, remove(GATE_A)), None, "defined", False),
    ("QA HOLD", HOLD, None, "building", False, "/agentic-pm:develop onboarding-checklist"),
    ("built, waiting for QA", BUILT, None, "building", False, "/agentic-pm:qa onboarding-checklist"),
    ("QA READY", AFTER_QA, None, "verified", False, "/agentic-pm:gate-b onboarding-checklist"),
]


def run_stage_case(mutate, extra):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / GOLDEN.name
        shutil.copytree(GOLDEN, work)
        mutate(work)
        if extra:
            (Path(tmp) / extra).mkdir()
        return {r["feature"]: r for r in ch.stages(tmp)}[GOLDEN.name]


def built(stage):
    """Turn the reference folder into a built feature: Gate A GO plus delivery evidence ('pending' or 'ready')."""
    def apply(d):
        eng = d / "engineer"
        shutil.copy(eng / "gate-a-decision.md", d / GATE_A)
        shutil.copy(eng / ("delivery-evidence-pending.md" if stage == "pending" else "delivery-evidence.md"), d / QA)
    return apply


def develop_check(d):
    return ac.check_develop(d, build_dir=d / "engineer" / "intake-app")


GOLDEN_COLUMNS = {"KPI-1": "trial_to_paid_pct", "KPI-2": "invite_by_day3_pct", "G-1": "day1_tickets_per_100"}


def analytics_check(d):
    return ac.check_analytics(d, GOLDEN / "outcome-contract.md", METRICS, "week_start", "2026-12-14", GOLDEN_COLUMNS)


def research_check(d):
    return ac.check_research(d, ROOT, RESEARCH_INPUTS)


# Agent checks on the hand-written reference outputs for sample-data/research.
# (name, mutation, check, expected code or None for "must pass")
AGENT_CASES = [
    ("reference Evidence Pack passes research checks", lambda d: None, research_check, None),
    ("reference Outcome Contract passes roadmap checks", lambda d: None, ac.check_roadmap, None),
    ("an input file is not a source", drop_lines("evidence-pack.md", r"\| SRC-5 \|"), research_check, "INPUT_NOT_COVERED"),
    ("a source path does not exist",
     edit("evidence-pack.md", "interview-notes-rm-a.md", "interview-notes-rm-z.md"), research_check, "SOURCE_PATH_MISSING"),
    ("a source no finding uses",
     chain(edit_all("evidence-pack.md", ", SRC-5", ""),
           edit("evidence-pack.md", "Sources: SRC-5. Confidence: medium.", "Sources: SRC-4. Confidence: medium.")),
     research_check, "SOURCE_UNUSED"),
    ("pick is not a backlog item",
     edit(CONTRACT, "Standard intake form with custodian file ingestion (rank 1).", "A new mobile app."), ac.check_roadmap, "PICK_NOT_IN_BACKLOG"),
    ("only one backlog item", drop_lines(CONTRACT, r"\| [2345] \| "), ac.check_roadmap, "TOO_FEW_ITEMS"),
    ("reference Option Assessment passes prototype checks", lambda d: None, ac.check_prototype, None),
    ("reference Product Slice passes spec checks", lambda d: None, ac.check_spec, None),
    ("an option without a prototype folder",
     lambda d: shutil.rmtree(d / "prototypes" / "o-2-email-parser"), ac.check_prototype, "PROTOTYPE_MISSING"),
    ("an option left out of the comparison", drop_lines(OPTIONS, r"\| O-3 \|"), ac.check_prototype, "OPTION_NOT_COMPARED"),
    ("an option nobody tried", drop_lines(OPTIONS, r"- \*\*O-2\*\* In the walkthrough"), ac.check_prototype, "OPTION_NOT_TRIED"),
    ("only one option",
     chain(drop_lines(OPTIONS, r"- \*\*O-[23]\*\*"), drop_lines(OPTIONS, r"\| O-[23] \|")), ac.check_prototype, "TOO_FEW_OPTIONS"),
    ("the spec agent decided Gate A",
     chain(edit(GATE_A, "Decision: PENDING", "Decision: GO"), edit(GATE_A, "- Name: pending", "- Name: Product Lead (sample)")),
     ac.check_spec, "AGENT_DECIDED_GATE"),
    ("Gate A not prepared", remove(GATE_A), ac.check_spec, "GATE_A_NOT_PREPARED"),
    ("an NFR with no measurement",
     edit(SLICE, "under normal load, measured by upload-to-parsed timestamps", "under normal load"), ac.check_spec, "NFR_FORMAT"),
    ("an empty design section", empty_section(SLICE, "Design"), ac.check_spec, "DESIGN_EMPTY"),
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
    # Analytics: the next cycle's baseline against sample-data/metrics/trial-funnel.csv.
    ("golden metrics baseline passes analytics checks", lambda d: None, analytics_check, None, NEXT_CYCLE),
    ("a number that is not in the data",
     edit(BASELINE, "| 11% | 10.2% | no |", "| 11% | 10.9% | no |"), analytics_check, "ACTUAL_MISMATCH", NEXT_CYCLE),
    ("a target that is easier than the contract",
     edit(BASELINE, "| 8% | 11% | 10.2% | no |", "| 8% | 10% | 10.2% | yes |"), analytics_check, "TARGET_CHANGED", NEXT_CYCLE),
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

# Spreadsheet exports for kpi_window.py. (name, CSV text, exit code, conv baseline and actual or None)
KPI_CASES = [
    ("an Excel export with a BOM, percent and money", '\ufeffweek,conv,rev\n2026-01-05,8.1%,"$1,200"\n2026-01-12,9%,"$1,300"\n', 0, (8.1, 9.0)),
    ("dates that are not YYYY-MM-DD", "week,conv,rev\n10/05/2026,8,1\n12/01/2026,9,1\n", 2, None),
    ("a cell that is not a number", "week,conv,rev\n2026-01-05,n/a,1\n2026-01-12,9,1\n", 2, None),
    ("a decimal comma", 'week,conv,rev\n2026-01-05,"8,1",1\n2026-01-12,9,1\n', 2, None),
]


def run_kpi_case(text):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "export.csv"
        path.write_text(text, encoding="utf-8")
        out = subprocess.run([sys.executable, str(PLUGIN / "scripts" / "kpi_window.py"), str(path), "--date-col", "week",
                              "--release", "2026-01-12", "--metrics", "conv,rev", "--json"], capture_output=True, text=True)
    conv = json.loads(out.stdout)["conv"] if out.returncode == 0 else None
    return out.returncode, (conv["baseline"], conv["actual"]) if conv else None


def run_agent_case(mutate, check, base=REFERENCE):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / base.name
        shutil.copytree(base, work)
        mutate(work)
        return check(work)


def run_case(mutate, base=GOLDEN):
    with tempfile.TemporaryDirectory() as tmp:
        features = Path(tmp) / "features"
        shutil.copytree(GOLDEN.parent, features)  # with the other cycle beside it, as in a real project
        mutate(features / base.name)
        return ch.check_feature(features / base.name)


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

    for name, mutate, expected in BASELINE_CASES:
        codes = {i.code for i in run_case(mutate, NEXT_CYCLE)}
        ok = (not codes) if expected is None else (expected in codes)
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'}  baseline: {name}" + (f" -> {expected}" if expected else "") + ("" if ok else f" (got {sorted(codes)})"))

    for name, mutate, expected in COMPANY_CASES:
        codes = {i.code for i in run_case(mutate)}
        ok = (not codes) if expected is None else (expected in codes)
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'}  company skills: {name}" + (f" -> {expected}" if expected else "") + ("" if ok else f" (got {sorted(codes)})"))

    for name, mutate, extra, stage, closed, *step in STAGE_CASES:
        try:
            got = run_stage_case(mutate, extra)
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

    for name, text, code, numbers in KPI_CASES:
        ok = run_kpi_case(text) == (code, numbers)
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'}  metrics: {name}" + ("" if ok else f" (got {run_kpi_case(text)})"))

    plugin_cases = [("skills", skills_check, *c) for c in SKILL_CASES] + [("ux", ux.check_ux, *c) for c in UX_CASES]
    for kind, check, name, mutate, expected in plugin_cases:
        issues = run_agent_case(mutate, check, PLUGIN)
        codes = {i.code for i in issues}
        ok = (not codes) if expected is None else (expected in codes)
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {kind}: {name}" + (f" -> {expected}" if expected else ""))
        for i in issues if not ok else []:
            print(f"      {i.code} {i.file}: {i.message}")

    script_results = script_checks.run()
    for name, problem in script_results:
        failures += bool(problem)
        print(f"{'FAIL' if problem else 'PASS'}  scripts: {name}" + (f" ({problem})" if problem else ""))

    total = 3 + len(script_results) + len(BASELINE_CASES) + len(plugin_cases) + len(KPI_CASES) + len(AGENT_CASES) + len(STAGE_CASES) + len(POSITIVE_CASES) + len(NEGATIVE_CASES) + len(COMPANY_CASES)
    print(f"\n{total - failures}/{total} eval cases passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
