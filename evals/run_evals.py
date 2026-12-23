#!/usr/bin/env python3
"""Run the Agentic-PM eval suite.

1. Lint the handoff templates.
2. Check the golden fixture: it must pass with no issues.
3. Put the golden fixture into other valid states (waiting at a gate, HOLD,
   raw numbers beside bands): each must still pass.
4. Break the golden fixture in known ways: each break must be caught with the
   expected issue code. This proves the checker catches what it claims to.
5. Check that every agent can load the skills it names, and break that too.
6. Check that no command, help text or next step sends the user to a dead end.

Usage: python3 evals/run_evals.py
Exit code is 0 when every case behaves as expected.
"""

import csv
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
import skill_checks as sc  # noqa: E402
import ux_checks as ux  # noqa: E402

PLUGIN = ROOT / "plugins" / "agentic-pm"
GOLDEN = ROOT / "evals" / "fixtures" / "onboarding-checklist"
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
            (d / f).unlink()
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
GATE_B = "gate-b-review.md"
SLICE = "product-slice.md"
QA = "delivery-evidence.md"
CONTRACT = "outcome-contract.md"
OPTIONS = "option-assessment.md"

REWORK = chain(remove(QA, GATE_B), edit(GATE_A, "Decision: GO", "Decision: REWORK"))


def rework(target):
    return chain(REWORK, edit(GATE_A, "## Conditions\n\n", f"## Conditions\n\n- Rework: {target}\n"))


# Valid states that must pass with zero issues.
POSITIVE_CASES = [
    ("a REWORK that says what goes back", rework("slice")),
    ("slice waiting for Gate A", remove(GATE_A, QA, GATE_B)),
    ("Gate A pending on a finished slice",
     chain(remove(QA, GATE_B), edit(GATE_A, "Decision: GO", "Decision: PENDING"),
           edit(GATE_A, "- Name: Product Lead (sample)", "- Name: pending"))),
    ("Gate B waiting for the Product Lead",
     chain(edit(GATE_B, "Decision: CONTINUE", "Decision: PENDING"),
           edit(GATE_B, "- Name: Product Lead (sample)", "- Name: pending"))),
    ("raw numbers beside bands",
     edit(CONTRACT, "| 2 | 1 | 4 | 0.75 | 1.00 |", "| 2 (€20k) | 1 (1 wk) | 4 | 0.75 | 1.00 |")),
    ("story heading with a colon after the ID",
     edit(SLICE, "### S-2 Invite a teammate", "### S-2: Invite a teammate")),
    ("a person named Claude signs Gate A",
     edit(GATE_A, "- Name: Product Lead (sample)", "- Name: Claude Martin")),
    ("QA HOLD with a failure, before Gate B",
     chain(remove(GATE_B), edit(QA, "Verdict: RELEASE", "Verdict: HOLD"), edit(QA, "- Merged by: Engineer (sample)", "- Merged by: not merged"),
           edit(QA, "| pass | test_invite_from_checklist |", "| fail | test_invite_from_checklist |"))),
    ("build waiting for QA (verdict PENDING)", chain(remove(GATE_B), edit(QA, "Verdict: RELEASE", "Verdict: PENDING"), edit(QA, "- Merged by: Engineer (sample)", "- Merged by: not merged"),
           edit(QA, "written_by: qa-agent", "written_by: development-agent"),
           edit_all(QA, "| pass |", "| pending |"))),
    ("deliverable with no repository",
     chain(chain(remove(GATE_B), edit(QA, "Verdict: RELEASE", "Verdict: PENDING"), edit(QA, "- Merged by: Engineer (sample)", "- Merged by: not merged"),
           edit(QA, "written_by: qa-agent", "written_by: development-agent"),
           edit_all(QA, "| pass |", "| pending |")), edit(QA, "- Branch: feat/onboarding-checklist", "- Branch: n/a: no repository"),
           edit(QA, "- Pull request: https://example.com/pr/101", "- Pull request: n/a: no repository"))),
    ("QA RELEASE before a person merges", chain(remove(GATE_B), edit(QA, "- Merged by: Engineer (sample)", "- Merged by: not merged"))),
    ("KPI where lower is better", edit(GATE_B, "| KPI-1 | 8% | 11% | 10.2% | no |", "| KPI-1 | 72 h | 48 h | 40 h | yes |")),
    ("Gate B prepared before data arrived",
     chain(edit(GATE_B, "Decision: CONTINUE", "Decision: PENDING"), edit(GATE_B, "- Name: Product Lead (sample)", "- Name: pending"),
           edit(GATE_B, "| 10.2% | no |", "| no data yet | unknown |"))),
    ("guardrail limit in words", edit(GATE_B, "| G-1 | Not above 4 | 3.1 | yes |", "| G-1 | Not above today's rate | 3.1 | yes |")),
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
    ("Gate B decided by an agent", edit(GATE_B, "- Name: Product Lead (sample)", "- Name: analytics-agent"), "GATE_SIGNED_BY_AGENT"),
    ("gate signed as Claude", edit(GATE_A, "- Name: Product Lead (sample)", "- Name: Claude"), "GATE_SIGNED_BY_AGENT"),
    ("two Decision lines", edit(GATE_A, "Decision: GO", "Decision: GO\n\nDecision: NO-GO"), "DUPLICATE_DECISION"),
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
    ("RELEASE with failed tests in Test results",
     edit(QA, "42 passed, 0 failed", "42 passed, 5 failed"), "RELEASE_WITH_FAILURES"),
    ("acceptance criterion without a result", drop_lines(QA, r"\| S-1 \| Panel hidden"), "CRITERION_NOT_VERIFIED"),
    ("story heading without an ID", edit(SLICE, "### S-1 Show the checklist", "### Show the checklist"), "STORY_NO_ID"),
    ("finding cites unknown source", edit("evidence-pack.md", "Sources: SRC-3. Confidence: high", "Sources: SRC-9. Confidence: high"), "UNKNOWN_SOURCE"),
    ("finding cites no source", edit("evidence-pack.md", "Sources: SRC-3. Confidence: high", "Confidence: high"), "FINDING_NO_SOURCE"),
    ("confidence above 0.25 with no evidence", edit(CONTRACT, "| 0.26 | E-3 |", "| 0.26 | none |"), "UNEVIDENCED_CONFIDENCE"),
    ("file names another feature", edit(SLICE, "feature: onboarding-checklist", "feature: dark-mode"), "FEATURE_MISMATCH"),
    ("RELEASE with a blank result",
     edit(QA, "| pass | test_invite_from_checklist |", "|  | test_invite_from_checklist |"), "BAD_RESULT"),
    # Engineer lane
    ("PR merged by an agent", edit(QA, "- Merged by: Engineer (sample)", "- Merged by: development-agent"), "MERGED_BY_AGENT"),
    ("merged on a HOLD", chain(remove(GATE_B), edit(QA, "Verdict: RELEASE", "Verdict: HOLD")), "MERGED_BEFORE_RELEASE"),
    ("merged before QA verified", chain(remove(GATE_B), edit(QA, "Verdict: RELEASE", "Verdict: PENDING")), "MERGED_BEFORE_RELEASE"),
    ("RELEASE with a pending result",
     edit(QA, "| pass | test_invite_from_checklist |", "| pending | test_invite_from_checklist |"), "RESULT_NOT_VERIFIED"),
    ("HOLD with a pending result",
     chain(remove(GATE_B), edit(QA, "Verdict: RELEASE", "Verdict: HOLD"), edit(QA, "- Merged by: Engineer (sample)", "- Merged by: not merged"),
           edit(QA, "| pass | test_invite_from_checklist |", "| pending | test_invite_from_checklist |")), "RESULT_NOT_VERIFIED"),
    ("no branch named", edit(QA, "- Branch: feat/onboarding-checklist", "- Branch:"), "NO_BRANCH"),
    ("Gate B before QA verified", edit(QA, "Verdict: RELEASE", "Verdict: PENDING"), "GATE_B_AFTER_HOLD"),
    ("KPI not reviewed at Gate B", edit(GATE_B, "| KPI-2 | 38%", "| KPI-3 | 38%"), "KPI_NOT_REVIEWED"),
    ("guardrail not reviewed at Gate B", drop_lines(GATE_B, r"\| G-1 \|"), "GUARDRAIL_NOT_REVIEWED"),
    # Gate B results
    ("KPI marked met below target", edit(GATE_B, "| 10.2% | no |", "| 10.2% | yes |"), "MET_MISMATCH"),
    ("guardrail marked broken while it held", edit(GATE_B, "| 3.1 | yes |", "| 3.1 | no |"), "HELD_MISMATCH"),
    ("Met is not yes, no or unknown", edit(GATE_B, "| 10.2% | no |", "| 10.2% | almost |"), "BAD_MET"),
    ("Met unknown despite data", edit(GATE_B, "| 10.2% | no |", "| 10.2% | unknown |"), "BAD_MET"),
    ("CONTINUE with no new source", empty_section(GATE_B, "New sources for research"), "NO_NEW_SOURCES"),
    ("Gate B before anyone released", edit(QA, "- Merged by: Engineer (sample)", "- Merged by: not merged"), "GATE_B_BEFORE_RELEASE"),
    # Structure
    ("short table row", edit(OPTIONS, "| O-2 | 1 | 1 | 2 | 0.5 | 0.50 | Users skip it |", "| O-2 | 1 | 1 | 2 | 0.5 |"), "SHORT_ROW"),
    ("required section missing", drop_section("evidence-pack.md", "Gaps and open questions"), "MISSING_SECTION"),
    ("placeholder left in", edit(OPTIONS, "The side-panel checklist. It has", "{{option}}. It has"), "PLACEHOLDER"),
    ("upstream file missing", remove(OPTIONS), "MISSING_UPSTREAM"),
    ("no front matter", edit("evidence-pack.md", "---\nartifact: evidence-pack", "artifact: evidence-pack"), "MISSING_FRONT_MATTER"),
]


# (name, mutation, extra folder to create beside it or None, expected stage, expected closed, text the next step must have)
STAGE_CASES = [
    ("full cycle, Gate B CONTINUE, no next folder", lambda d: None, None, "gate-b", False),
    ("Gate B CONTINUE with the next cycle folder", lambda d: None, "onboarding-checklist-2", "closed", True),
    ("Gate B STOP", edit(GATE_B, "Decision: CONTINUE", "Decision: STOP"), None, "closed", True),
    ("Gate A NO-GO", chain(remove(QA, GATE_B), edit(GATE_A, "Decision: GO", "Decision: NO-GO")), None, "closed", True),
    ("Gate A REWORK on the slice", rework("slice"), None, "compared", False, "/agentic-pm:spec onboarding-checklist"),
    ("Gate A REWORK on the option", rework("option"), None, "framed", False, "/agentic-pm:prototype onboarding-checklist"),
    ("KPIs not confirmed yet", chain(remove(OPTIONS, SLICE, GATE_A, QA, GATE_B), edit(CONTRACT, "status: handed-off", "status: draft")),
     None, "sensed", False, "/agentic-pm:roadmap onboarding-checklist to confirm"),
    ("option not confirmed yet", chain(remove(SLICE, GATE_A, QA, GATE_B), edit(OPTIONS, "status: handed-off", "status: draft")),
     None, "framed", False, "/agentic-pm:prototype onboarding-checklist to confirm"),
    ("Gate A PENDING", chain(remove(QA, GATE_B), edit(GATE_A, "Decision: GO", "Decision: PENDING")), None, "gate-a", False),
    ("slice waiting for Gate A", remove(GATE_A, QA, GATE_B), None, "defined", False),
    ("QA HOLD", chain(remove(GATE_B), edit(QA, "Verdict: RELEASE", "Verdict: HOLD")), None, "building", False),
    ("built, waiting for QA", chain(remove(GATE_B), edit(QA, "Verdict: RELEASE", "Verdict: PENDING"), edit(QA, "- Merged by: Engineer (sample)", "- Merged by: not merged"),
           edit(QA, "written_by: qa-agent", "written_by: development-agent"),
           edit_all(QA, "| pass |", "| pending |")), None, "building", False),
    ("QA RELEASE, not merged yet", chain(remove(GATE_B), edit(QA, "- Merged by: Engineer (sample)", "- Merged by: not merged")),
     None, "verified", False),
    ("released, waiting for measurement", remove(GATE_B), None, "measuring", False),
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
    """Turn the reference folder into a built feature: Gate A GO plus delivery evidence ('pending' or 'release')."""
    def apply(d):
        eng = d / "engineer"
        shutil.copy(eng / "gate-a-decision.md", d / GATE_A)
        shutil.copy(eng / ("delivery-evidence-pending.md" if stage == "pending" else "delivery-evidence.md"), d / QA)
    return apply


def develop_check(d):
    return ac.check_develop(d, build_dir=d / "engineer" / "intake-app")


GOLDEN_COLUMNS = {"KPI-1": "trial_to_paid_pct", "KPI-2": "invite_by_day3_pct", "G-1": "day1_tickets_per_100"}


def analytics_check(d):
    return ac.check_analytics(d, METRICS, "week_start", "2026-12-14", GOLDEN_COLUMNS)


PENDING_GATE_B = chain(edit(GATE_B, "Decision: CONTINUE", "Decision: PENDING"),
                       edit(GATE_B, "- Name: Product Lead (sample)", "- Name: pending"),
                       edit(GATE_B, "- Date: 2027-03-31", "- Date: pending"))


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
    ("reference QA evidence passes QA checks", built("release"), ac.check_qa, None),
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
     chain(built("release"), edit(QA, "Verdict: RELEASE", "Verdict: PENDING")), ac.check_qa, "NO_VERDICT"),
    ("QA gave RELEASE where HOLD was due",
     built("release"), lambda d: ac.check_qa(d, expect="HOLD"), "WRONG_VERDICT"),
    ("QA recorded a merge", chain(built("release"), edit(QA, "- Merged by: not merged", "- Merged by: qa-agent")),
     ac.check_qa, "MERGED"),
    # Analytics: the golden fixture's Gate B review against sample-data/metrics/trial-funnel.csv.
    ("golden Gate B review passes analytics checks", PENDING_GATE_B, analytics_check, None, GOLDEN),
    ("analytics agent decided Gate B", lambda d: None, analytics_check, "AGENT_DECIDED_GATE", GOLDEN),
    ("an actual that is not in the data",
     chain(PENDING_GATE_B, edit(GATE_B, "| 10.2% | no |", "| 10.9% | no |")), analytics_check, "ACTUAL_MISMATCH", GOLDEN),
    ("no release date", chain(PENDING_GATE_B, edit(GATE_B, "- Released: 2026-12-14", "- Released: soon")),
     analytics_check, "NO_RELEASE_DATE", GOLDEN),
    ("no new sources", chain(PENDING_GATE_B, empty_section(GATE_B, "New sources for research")),
     analytics_check, "NO_NEW_SOURCES", GOLDEN),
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
    ("a help text with an old version", edit("commands/help.md", "Agentic-PM 2.", "Agentic-PM 1."), "VERSION_MISMATCH"),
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

    total = 3 + len(plugin_cases) + len(KPI_CASES) + len(AGENT_CASES) + len(STAGE_CASES) + len(POSITIVE_CASES) + len(NEGATIVE_CASES)
    print(f"\n{total - failures}/{total} eval cases passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
