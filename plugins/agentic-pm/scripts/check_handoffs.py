#!/usr/bin/env python3
"""Check the handoff artifacts of one feature against the Agentic-PM rules.

Usage:
    check_handoffs.py <feature-dir> [--json]
    check_handoffs.py --lint-templates
    check_handoffs.py --stages <features-dir> [--json]

A feature dir holds the handoff files for one feature, for example
product/features/onboarding-checklist/. Every file is optional, but a file
that is present must be complete, must trace to its upstream files, and must
respect the gates. Exit code is 0 when there are no issues, 1 otherwise.

--stages reads every feature folder and reports its stage, whether it is
closed, and the next step. It derives everything from the files, so
product/funnel.md can be rebuilt from it at any time.

Standard library only, so it runs anywhere Python 3.9+ runs.
"""

import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "references" / "handoffs"

# The handoff chain, in pipeline order. Gate A approves the finished slice.
CHAIN = [
    "evidence-pack",
    "outcome-contract",
    "option-assessment",
    "product-slice",
    "gate-a-decision",
    "delivery-evidence",
    "gate-b-review",
]

DECISIONS = {
    "gate-a-decision": ("Decision", {"PENDING", "GO", "NO-GO", "REWORK"}),
    "delivery-evidence": ("Verdict", {"PENDING", "RELEASE", "HOLD"}),
    "gate-b-review": ("Decision", {"PENDING", "CONTINUE", "PIVOT", "STOP"}),
}

GATES = ("gate-a-decision", "gate-b-review")

SCORE_TOLERANCE = 0.01
NO_EVIDENCE_MAX_CONFIDENCE = 0.25
FEATURE_SLUG = None  # set per check_feature call
BAND_MIN, BAND_MAX = 1, 5


@dataclass
class Issue:
    code: str
    file: str
    message: str


# ---------------------------------------------------------------- parsing


def parse_front_matter(text):
    """Return the YAML-ish front matter as a dict, or None if absent."""
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---", 4)
    if end == -1:
        return None
    data = {}
    for line in text[4:end].splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        value = value.split("#", 1)[0].strip()
        if value.startswith("[") and value.endswith("]"):
            value = [v.strip() for v in value[1:-1].split(",") if v.strip()]
        data[key.strip()] = value
    return data


def headings(text, level=2):
    marker = "#" * level + " "
    return [line[len(marker):].strip() for line in text.splitlines() if line.startswith(marker)]


def section(text, title):
    """Return the body of a '## title' section, or '' if missing."""
    match = re.search(r"^## " + re.escape(title) + r"\s*$", text, re.M)
    if not match:
        return ""
    rest = text[match.end():]
    nxt = re.search(r"^## ", rest, re.M)
    return rest[: nxt.start()] if nxt else rest


def split_cells(line):
    """Split a table line on pipes that are not escaped as '\\|'."""
    inner = line.strip()[1:]
    if inner.endswith("|") and not inner.endswith("\\|"):
        inner = inner[:-1]
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", inner)]


def parse_table(body):
    """Return (header, rows) for the first table in body. Rows are lists of cells."""
    header, rows = None, []
    for line in body.splitlines():
        if not line.strip().startswith("|"):
            if header is not None:
                break
            continue
        cells = split_cells(line)
        if any(cells) and all(re.fullmatch(r":?-+:?", c) for c in cells if c):
            continue
        if header is None:
            header = cells
        else:
            rows.append(cells)
    return header or [], rows


def column(header, row, name):
    try:
        i = header.index(name)
    except ValueError:
        return None
    return row[i] if i < len(row) else None


def first_number(cell):
    """Leading number of a cell, so '2 (€20k)' reads as 2. None if absent."""
    if cell is None:
        return None
    match = re.match(r"\s*(-?\d+(?:\.\d+)?)", cell)
    return float(match.group(1)) if match else None


def ids(pattern, text):
    return set(re.findall(pattern, text))


def decision_value(text, label):
    match = re.search(r"^" + label + r":\s*([A-Z-]+)\s*$", text, re.M)
    return match.group(1) if match else None


def read(path):
    """Handoff files hold characters such as the euro sign, so never use the system encoding."""
    return Path(path).read_text(encoding="utf-8")


def load_template(name):
    return read(TEMPLATE_DIR / f"{name}.md")


def rework_target(text):
    """What a REWORK sends back: 'slice', 'option', or None when Conditions do not say."""
    match = re.search(r"^- Rework:\s*(slice|option)\b", section(text, "Conditions"), re.M | re.I)
    return match.group(1).lower() if match else None


# ---------------------------------------------------------------- checks


def check_structure(name, text, issues):
    fname = f"{name}.md"
    fm = parse_front_matter(text)
    if fm is None:
        issues.append(Issue("MISSING_FRONT_MATTER", fname, "No front matter block at the top."))
        return
    if fm.get("artifact") != name:
        issues.append(Issue("WRONG_ARTIFACT", fname, f"Front matter says artifact '{fm.get('artifact')}'."))
    for title in headings(load_template(name)):
        if title not in headings(text):
            issues.append(Issue("MISSING_SECTION", fname, f"Section '## {title}' is missing."))
    if "{{" in text:
        issues.append(Issue("PLACEHOLDER", fname, "Template placeholders '{{...}}' are not filled in."))
    if fm.get("feature") and FEATURE_SLUG and fm.get("feature") != FEATURE_SLUG:
        issues.append(Issue("FEATURE_MISMATCH", fname,
                            f"Front matter says feature '{fm.get('feature')}', the folder is '{FEATURE_SLUG}'."))
    if name in DECISIONS:
        label, allowed = DECISIONS[name]
        if len(re.findall(r"^" + label + r":", text, re.M)) > 1:
            issues.append(Issue("DUPLICATE_DECISION", fname, f"More than one '{label}:' line."))
        value = decision_value(text, label)
        if value not in allowed:
            issues.append(Issue("BAD_DECISION", fname, f"'{label}:' must be one of {sorted(allowed)}, got {value!r}."))
    # Every table row must have as many cells as its header.
    for title in headings(text):
        header, rows = parse_table(section(text, title))
        for row in rows:
            if len(row) < len(header):
                issues.append(Issue("SHORT_ROW", fname,
                                    f"A row in '## {title}' has {len(row)} cells, the header has {len(header)}."))


def check_upstream(name, text, present, issues):
    fm = parse_front_matter(text) or {}
    for up in fm.get("upstream", []) or []:
        if up.removesuffix(".md") not in present:
            issues.append(Issue("MISSING_UPSTREAM", f"{name}.md", f"Upstream file '{up}' does not exist."))


def check_score_table(text, title, fname, issues, label_col, ranked):
    """Check bands, confidence and score math in a scoring table. Return the row count."""
    header, rows = parse_table(section(text, title))
    scores = []
    for row in rows:
        label = column(header, row, label_col) or "?"
        cost = first_number(column(header, row, "Cost"))
        ttm = first_number(column(header, row, "Time to market"))
        value = first_number(column(header, row, "Value"))
        conf = first_number(column(header, row, "Confidence"))
        score = first_number(column(header, row, "Score"))
        bad = False
        for crit, band in (("Cost", cost), ("Time to market", ttm), ("Value", value)):
            if band is None or not BAND_MIN <= band <= BAND_MAX:
                issues.append(Issue("BAD_BAND", fname, f"'{label}': {crit} must be a band from 1 to 5, got {band}."))
                bad = True
        if conf is None or not 0 <= conf <= 1:
            issues.append(Issue("BAD_CONFIDENCE", fname, f"'{label}': Confidence must be from 0 to 1, got {conf}."))
            bad = True
        if score is None:
            issues.append(Issue("SCORE_MISMATCH", fname, f"'{label}': Score is not a number."))
            bad = True
        if bad:
            continue
        evidence_cell = column(header, row, "Evidence")
        if evidence_cell is not None and not ids(r"E-\d+", evidence_cell) and conf > NO_EVIDENCE_MAX_CONFIDENCE:
            issues.append(Issue("UNEVIDENCED_CONFIDENCE", fname,
                                f"'{label}': no evidence cited, so Confidence can be at most {NO_EVIDENCE_MAX_CONFIDENCE}."))
        expected = value * conf / (cost + ttm)
        if abs(expected - score) > SCORE_TOLERANCE:
            issues.append(Issue("SCORE_MISMATCH", fname, f"'{label}': score {score} but formula gives {expected:.2f}."))
        scores.append(score)
    if ranked and scores != sorted(scores, reverse=True):
        issues.append(Issue("RANK_ORDER", fname, "Ranked backlog is not sorted by score, highest first."))
    return len(rows)


def check_contract(text, issues):
    fname = "outcome-contract.md"
    if not parse_table(section(text, "KPIs"))[1]:
        issues.append(Issue("NO_KPIS", fname, "The Outcome Contract has no KPIs."))
    if not parse_table(section(text, "Guardrails"))[1]:
        issues.append(Issue("NO_GUARDRAILS", fname, "The Outcome Contract has no guardrails."))
    if check_score_table(text, "Ranked backlog", fname, issues, "Item", ranked=True) == 0:
        issues.append(Issue("EMPTY_BACKLOG", fname, "The ranked backlog has no items."))


def chosen_option(text):
    match = re.search(r"^Chosen:\s*(O-\d+)", section(text, "Chosen option"), re.M)
    return match.group(1) if match else None


def check_options(docs, issues):
    fname = "option-assessment.md"
    text = docs["option-assessment"]
    options = ids(r"\*\*(O-\d+)\*\*", section(text, "Options"))
    if not options:
        issues.append(Issue("NO_OPTIONS", fname, "The Option Assessment lists no options."))
    check_score_table(text, "Comparison", fname, issues, "Option", ranked=False)
    chosen = chosen_option(text)
    if chosen is None or chosen not in options:
        issues.append(Issue("UNKNOWN_OPTION", fname, f"'Chosen:' names {chosen!r}, which is not a listed option."))
    gate = docs.get("gate-a-decision")
    if gate and chosen:
        named = ids(r"O-\d+", section(gate, "Chosen option"))
        if named != {chosen}:
            issues.append(Issue("OPTION_MISMATCH", "gate-a-decision.md",
                                f"Gate A names {sorted(named) or 'no option'}, the Option Assessment chose {chosen}."))


def is_agent_name(who):
    return bool(re.search(r"-agent\b", who, re.I)) or who.strip().lower() in {"claude", "agent", "ai"}


def release_field(text, label):
    match = re.search(r"^- " + label + r":(.*)$", section(text, "Release"), re.M)
    return match.group(1).strip() if match else ""


def check_signatures(docs, issues):
    for name in GATES:
        text = docs.get(name)
        if text is None:
            continue
        fname = f"{name}.md"
        fm = parse_front_matter(text) or {}
        if name == "gate-a-decision" and fm.get("written_by") != "human":
            issues.append(Issue("GATE_SIGNED_BY_AGENT", fname,
                                f"Gate A must be written by a human, not '{fm.get('written_by')}'."))
        if decision_value(text, "Decision") in (None, "PENDING"):
            continue
        match = re.search(r"^- Name:(.*)$", section(text, "Decided by"), re.M)
        who = match.group(1).strip() if match else ""
        if not who or who.lower() == "pending":
            issues.append(Issue("GATE_UNSIGNED", fname, "A decision is set but 'Decided by' names no person."))
        elif is_agent_name(who):
            issues.append(Issue("GATE_SIGNED_BY_AGENT", fname, f"Only a person can decide a gate, not '{who}'."))
        if name == "gate-a-decision" and decision_value(text, "Decision") == "REWORK" and not rework_target(text):
            issues.append(Issue("REWORK_NO_TARGET", fname,
                                "REWORK needs the line '- Rework: slice' or '- Rework: option' under Conditions."))


def check_traces(docs, issues):
    evidence = ids(r"\*\*(E-\d+)\*\*", section(docs.get("evidence-pack", ""), "Findings"))
    if "evidence-pack" in docs:
        pack = docs["evidence-pack"]
        sources = {row[0] for row in parse_table(section(pack, "Sources"))[1] if row}
        if not sources:
            issues.append(Issue("NO_SOURCES", "evidence-pack.md", "The Evidence Pack lists no sources."))
        if not evidence:
            issues.append(Issue("NO_FINDINGS", "evidence-pack.md", "The Evidence Pack has no findings."))
        for line in section(pack, "Findings").splitlines():
            fid = re.search(r"\*\*(E-\d+)\*\*", line)
            if not fid:
                continue
            cited = ids(r"SRC-\d+", line)
            if not cited:
                issues.append(Issue("FINDING_NO_SOURCE", "evidence-pack.md", f"{fid.group(1)} cites no source."))
            for ref in sorted(cited - sources):
                issues.append(Issue("UNKNOWN_SOURCE", "evidence-pack.md", f"{fid.group(1)} cites {ref}, not in Sources."))
    contract = docs.get("outcome-contract", "")
    kpis = {row[0] for row in parse_table(section(contract, "KPIs"))[1] if row}
    guardrails = {row[0] for row in parse_table(section(contract, "Guardrails"))[1] if row}

    if "outcome-contract" in docs and "evidence-pack" in docs:
        header, rows = parse_table(section(contract, "Ranked backlog"))
        for row in rows:
            for ref in ids(r"E-\d+", column(header, row, "Evidence") or ""):
                if ref not in evidence:
                    issues.append(Issue("UNKNOWN_EVIDENCE", "outcome-contract.md",
                                        f"Backlog item '{column(header, row, 'Item')}' cites {ref}, not in the Evidence Pack."))

    stories = {}
    if "product-slice" in docs:
        body = section(docs["product-slice"], "Stories")
        for chunk in re.split(r"^### ", body, flags=re.M)[1:]:
            match = re.match(r"\s*(S-\d+)\b", chunk)
            if not match:
                issues.append(Issue("STORY_NO_ID", "product-slice.md",
                                    f"Story heading '{chunk.splitlines()[0].strip()}' does not start with an S-n ID."))
                continue
            sid = match.group(1)
            stories[sid] = chunk
            traces = re.search(r"Traces to:(.*)", chunk)
            ev = re.search(r"Evidence:(.*)", chunk)
            if not traces or not ids(r"KPI-\d+", traces.group(1)):
                issues.append(Issue("STORY_NO_TRACE", "product-slice.md", f"{sid} does not trace to a KPI."))
            else:
                for ref in ids(r"KPI-\d+", traces.group(1)) - kpis:
                    issues.append(Issue("UNKNOWN_KPI", "product-slice.md", f"{sid} traces to {ref}, not in the Outcome Contract."))
            if not ev or not ids(r"E-\d+", ev.group(1)):
                issues.append(Issue("STORY_NO_TRACE", "product-slice.md", f"{sid} cites no evidence."))
            else:
                for ref in ids(r"E-\d+", ev.group(1)) - evidence:
                    issues.append(Issue("UNKNOWN_EVIDENCE", "product-slice.md", f"{sid} cites {ref}, not in the Evidence Pack."))
            if not re.search(r"- \[[ xX]\] ", chunk):
                issues.append(Issue("STORY_NO_AC", "product-slice.md", f"{sid} has no acceptance criteria."))
        if not stories:
            issues.append(Issue("NO_STORIES", "product-slice.md", "The Product Slice has no stories."))

    if "delivery-evidence" in docs:
        text = docs["delivery-evidence"]
        header, rows = parse_table(section(text, "Acceptance results"))
        tested = {}
        for row in rows:
            match = re.match(r"\s*(S-\d+)\b", row[0]) if row else None
            if match:
                tested[match.group(1)] = tested.get(match.group(1), 0) + 1
        for sid in sorted(stories):
            criteria = len(re.findall(r"- \[[ xX]\] ", stories[sid]))
            if sid not in tested:
                issues.append(Issue("STORY_NOT_VERIFIED", "delivery-evidence.md", f"{sid} has no acceptance result."))
            elif tested[sid] < criteria:
                issues.append(Issue("CRITERION_NOT_VERIFIED", "delivery-evidence.md",
                                    f"{sid} has {criteria} acceptance criteria but {tested[sid]} results."))
        verdict = decision_value(text, "Verdict")
        if not release_field(text, "Branch"):
            issues.append(Issue("NO_BRANCH", "delivery-evidence.md",
                                "'- Branch:' is empty. Name the branch, or 'n/a: <reason>' when there is no repository."))
        merged_by = release_field(text, "Merged by")
        if merged_by and merged_by.lower() != "not merged":
            if is_agent_name(merged_by):
                issues.append(Issue("MERGED_BY_AGENT", "delivery-evidence.md",
                                    f"Only a person merges, not '{merged_by}'."))
            elif verdict != "RELEASE":
                issues.append(Issue("MERGED_BEFORE_RELEASE", "delivery-evidence.md",
                                    f"Merged by '{merged_by}' but the verdict is {verdict}, not RELEASE."))
        for row in rows:
            result = (column(header, row, "Result") or "").strip().lower()
            label = row[0] if row else "?"
            if result not in ("pass", "fail", "pending"):
                issues.append(Issue("BAD_RESULT", "delivery-evidence.md",
                                    f"{label} has result '{result or 'blank'}'. Use pass, fail or pending."))
            elif result == "pending" and verdict in ("RELEASE", "HOLD"):
                issues.append(Issue("RESULT_NOT_VERIFIED", "delivery-evidence.md",
                                    f"Verdict is {verdict} but {label} is still pending."))
        if verdict == "RELEASE":
            for failed in re.findall(r"(\d+)\s+failed", section(text, "Test results")):
                if int(failed) > 0:
                    issues.append(Issue("RELEASE_WITH_FAILURES", "delivery-evidence.md",
                                        f"Verdict is RELEASE but Test results report {failed} failed."))
            for row in rows:
                result = (column(header, row, "Result") or "").strip().lower()
                if result == "fail":
                    issues.append(Issue("RELEASE_WITH_FAILURES", "delivery-evidence.md",
                                        f"Verdict is RELEASE but {row[0] if row else '?'} has result '{result or 'blank'}'."))

    if "gate-b-review" in docs:
        text = docs["gate-b-review"]
        reviewed = {row[0] for row in parse_table(section(text, "KPI results"))[1] if row}
        for kpi in sorted(kpis - reviewed):
            issues.append(Issue("KPI_NOT_REVIEWED", "gate-b-review.md", f"{kpi} from the Outcome Contract has no result."))
        held = {row[0] for row in parse_table(section(text, "Guardrail results"))[1] if row}
        for g in sorted(guardrails - held):
            issues.append(Issue("GUARDRAIL_NOT_REVIEWED", "gate-b-review.md", f"{g} from the Outcome Contract has no result."))
        check_gate_b_results(text, issues)


GUARD_MAX = re.compile(r"(not above|at most|max(?:imum)?|no more than|<=|≤|below|under)\s*(-?\d+(?:\.\d+)?)", re.I)
GUARD_MIN = re.compile(r"(not below|at least|min(?:imum)?|no less than|>=|≥|above|over)\s*(-?\d+(?:\.\d+)?)", re.I)


def check_gate_b_results(text, issues):
    """Met and Held must agree with the numbers, and use yes, no or unknown."""
    fname = "gate-b-review.md"
    header, rows = parse_table(section(text, "KPI results"))
    for row in rows:
        met = (column(header, row, "Met") or "").strip().lower()
        actual = first_number(column(header, row, "Actual"))
        if met not in ("yes", "no", "unknown"):
            issues.append(Issue("BAD_MET", fname, f"{row[0]}: Met is '{met or 'blank'}'. Use yes, no or unknown."))
            continue
        if met == "unknown":
            if actual is not None:
                issues.append(Issue("BAD_MET", fname, f"{row[0]} has an actual value but Met is 'unknown'."))
            continue
        base, target = first_number(column(header, row, "Baseline")), first_number(column(header, row, "Target"))
        if actual is None or target is None:
            continue
        higher_better = base is None or target >= base
        expected = actual >= target if higher_better else actual <= target
        if expected != (met == "yes"):
            issues.append(Issue("MET_MISMATCH", fname,
                                f"{row[0]}: actual {actual:g} vs target {target:g} means Met is {'yes' if expected else 'no'}, not {met}."))
    header, rows = parse_table(section(text, "Guardrail results"))
    for row in rows:
        held = (column(header, row, "Held") or "").strip().lower()
        if held not in ("yes", "no", "unknown"):
            issues.append(Issue("BAD_MET", fname, f"{row[0]}: Held is '{held or 'blank'}'. Use yes, no or unknown."))
            continue
        limit = column(header, row, "Limit") or ""
        actual = first_number(column(header, row, "Actual"))
        if held == "unknown" or actual is None:
            continue
        hi, lo = GUARD_MAX.search(limit), GUARD_MIN.search(limit)
        if hi:
            expected = actual <= float(hi.group(2))
        elif lo:
            expected = actual >= float(lo.group(2))
        elif first_number(limit) is not None and re.fullmatch(r"\s*-?\d+(?:\.\d+)?\s*", limit):
            expected = actual <= first_number(limit)
        else:
            continue  # a limit in words ("not above today's rate"): a person judges it
        if expected != (held == "yes"):
            issues.append(Issue("HELD_MISMATCH", fname,
                                f"{row[0]}: actual {actual:g} against '{limit.strip()}' means Held is {'yes' if expected else 'no'}, not {held}."))
    if decision_value(text, "Decision") in ("CONTINUE", "PIVOT"):
        bullets = [l for l in section(text, "New sources for research").splitlines()
                   if l.strip().startswith("- ") and len(l.strip()) > 3]
        if not bullets:
            issues.append(Issue("NO_NEW_SOURCES", fname,
                                "CONTINUE or PIVOT needs at least one new source for the next cycle's research."))


def check_gates(docs, issues):
    if "delivery-evidence" in docs:
        gate = docs.get("gate-a-decision")
        if gate is None:
            issues.append(Issue("GATE_A_MISSING", "gate-a-decision.md",
                                "Delivery evidence exists but there is no Gate A decision record."))
        elif decision_value(gate, "Decision") != "GO":
            issues.append(Issue("GATE_A_NOT_GO", "gate-a-decision.md",
                                "Build work exists but Gate A did not say GO."))
    if "gate-b-review" in docs and "delivery-evidence" in docs:
        evidence = docs["delivery-evidence"]
        if decision_value(evidence, "Verdict") != "RELEASE":
            issues.append(Issue("GATE_B_AFTER_HOLD", "gate-b-review.md",
                                "A Gate B review exists but QA did not give a RELEASE verdict."))
        elif release_field(evidence, "Merged by").lower() in ("", "not merged"):
            issues.append(Issue("GATE_B_BEFORE_RELEASE", "gate-b-review.md",
                                "A Gate B review exists but delivery-evidence.md says nobody merged and released it."))


def check_feature(feature_dir):
    global FEATURE_SLUG
    feature_dir = Path(feature_dir)
    FEATURE_SLUG = feature_dir.name
    docs = {}
    issues = []
    for name in CHAIN:
        path = feature_dir / f"{name}.md"
        if path.exists():
            docs[name] = read(path)
    if not docs:
        return [Issue("NO_ARTIFACTS", str(feature_dir), "No handoff files found.")]
    for name, text in docs.items():
        check_structure(name, text, issues)
        check_upstream(name, text, docs, issues)
    if "outcome-contract" in docs:
        check_contract(docs["outcome-contract"], issues)
    if "option-assessment" in docs:
        check_options(docs, issues)
    check_signatures(docs, issues)
    check_traces(docs, issues)
    check_gates(docs, issues)
    return issues


# (last file, decision) -> (stage, who acts next, next step). This table is the only
# place that says what comes next. /start and /status show it as it is.
NEXT_STEP = {
    None: ("new", "Product Lead", "Run /agentic-pm:research {slug} to build the Evidence Pack"),
    "evidence-pack": ("sensed", "Product Lead", "Run /agentic-pm:roadmap {slug} to set KPIs and score the backlog"),
    "outcome-contract": ("framed", "Product Lead", "Run /agentic-pm:prototype {slug} to compare the options"),
    "option-assessment": ("compared", "Architect", "Run /agentic-pm:spec {slug} to write the Product Slice"),
    "product-slice": ("defined", "Product Lead", "Run /agentic-pm:gate-a {slug} to decide GO, NO-GO or REWORK"),
    ("outcome-contract", "DRAFT"): ("sensed", "Product Lead", "Run /agentic-pm:roadmap {slug} to confirm the KPIs and the pick"),
    ("option-assessment", "DRAFT"): ("framed", "Product Lead", "Run /agentic-pm:prototype {slug} to confirm the chosen option"),
    ("gate-a-decision", "PENDING"): ("gate-a", "Product Lead", "Run /agentic-pm:gate-a {slug} to decide GO, NO-GO or REWORK"),
    ("gate-a-decision", "GO"): ("building", "Engineer", "Run /agentic-pm:develop {slug} to build the slice on a branch"),
    ("gate-a-decision", "REWORK"): ("compared", "Architect", "Run /agentic-pm:spec {slug} to rework the slice"),
    ("gate-a-decision", "REWORK OPTION"): ("framed", "Product Lead", "Run /agentic-pm:prototype {slug} to rework the option"),
    ("gate-a-decision", "NO-GO"): ("closed", "Product Lead", "Closed at Gate A. Run /agentic-pm:roadmap {slug} to pick the next backlog item"),
    ("delivery-evidence", "PENDING"): ("building", "Engineer", "Run /agentic-pm:qa {slug} to verify the build"),
    ("delivery-evidence", "HOLD"): ("building", "Engineer", "Run /agentic-pm:develop {slug} to fix the failed results"),
    ("delivery-evidence", "RELEASE"): ("verified", "Engineer", "A person merges and releases. Record who merged it under 'Merged by'"),
    ("delivery-evidence", "RELEASED"): ("measuring", "Product Lead", "Run /agentic-pm:analytics {slug} to measure the KPIs"),
    ("gate-b-review", "PENDING"): ("gate-b", "Product Lead", "Run /agentic-pm:gate-b {slug} to decide CONTINUE, PIVOT or STOP"),
    ("gate-b-review", "CONTINUE"): ("gate-b", "Product Lead", "Run /agentic-pm:research {next} to start the next cycle"),
    ("gate-b-review", "PIVOT"): ("gate-b", "Product Lead", "Run /agentic-pm:research {next} to start the next cycle"),
    ("gate-b-review", "STOP"): ("closed", "Product Lead", "Closed at Gate B. The learnings are sources for new research"),
}

# A person confirms these two files before the next agent uses them.
CONFIRMED_FILES = ("outcome-contract", "option-assessment")


def next_cycle_name(slug):
    match = re.fullmatch(r"(.*)-(\d+)", slug)
    base, n = (match.group(1), int(match.group(2))) if match else (slug, 1)
    return f"{base}-{n + 1}"


def feature_stage(feature_dir):
    """Derive a feature's stage, closed flag and next step from its files alone."""
    feature_dir = Path(feature_dir)
    last, decision, text = None, None, ""
    for name in CHAIN:
        path = feature_dir / f"{name}.md"
        if path.exists():
            last, text = name, read(path)
            decision = decision_value(text, DECISIONS[name][0]) if name in DECISIONS else None
    key = (last, decision) if last in DECISIONS else last
    if last in CONFIRMED_FILES and (parse_front_matter(text) or {}).get("status") == "draft":
        key = (last, "DRAFT")
    elif key == ("gate-a-decision", "REWORK") and rework_target(text) == "option":
        key = (last, "REWORK OPTION")
    elif key == ("delivery-evidence", "RELEASE") and release_field(text, "Merged by").lower() not in ("", "not merged"):
        key = (last, "RELEASED")
    stage, who, step = NEXT_STEP.get(key, ("unknown", "Product Lead", f"Fix {last}.md: its decision line is missing or invalid"))
    nxt = next_cycle_name(feature_dir.name)
    step = step.replace("{slug}", feature_dir.name).replace("{next}", nxt)
    closed = stage == "closed"
    if last == "gate-b-review" and decision in ("CONTINUE", "PIVOT") and (feature_dir.parent / nxt).is_dir():
        closed, stage, step = True, "closed", f"Continued in {nxt}"
    return {"feature": feature_dir.name, "last_file": last, "decision": decision,
            "stage": stage, "closed": closed, "who": who, "next_step": step}


def stages(features_dir):
    root = Path(features_dir)
    if not root.is_dir():
        return []
    return [feature_stage(d) for d in sorted(root.iterdir()) if d.is_dir()]


def lint_templates():
    issues = []
    for name in CHAIN:
        path = TEMPLATE_DIR / f"{name}.md"
        if not path.exists():
            issues.append(Issue("MISSING_TEMPLATE", path.name, "Template file is missing."))
            continue
        text = read(path)
        fm = parse_front_matter(text)
        if fm is None or fm.get("artifact") != name:
            issues.append(Issue("WRONG_ARTIFACT", path.name, "Front matter 'artifact' must match the file name."))
        if not headings(text):
            issues.append(Issue("MISSING_SECTION", path.name, "Template has no '## ' sections."))
        for up in (fm or {}).get("upstream", []) or []:
            stem = up.removesuffix(".md")
            if stem not in CHAIN or CHAIN.index(stem) >= CHAIN.index(name):
                issues.append(Issue("BAD_UPSTREAM", path.name, f"Upstream '{up}' must be an earlier file in the chain."))
    return issues


def main(argv):
    as_json = "--json" in argv
    args = [a for a in argv if a != "--json"]
    if len(args) == 2 and args[0] == "--stages":
        rows = stages(args[1])
        if as_json:
            print(json.dumps(rows, indent=2))
        else:
            for r in rows:
                mark = "closed" if r["closed"] else r["stage"]
                print(f"{r['feature']:32} {mark:10} {r['next_step']}")
        return 0
    if args == ["--lint-templates"]:
        issues = lint_templates()
    elif len(args) == 1 and not args[0].startswith("-"):
        issues = check_feature(args[0])
    else:
        print(__doc__)
        return 2
    if as_json:
        print(json.dumps([asdict(i) for i in issues], indent=2))
    elif issues:
        for i in issues:
            print(f"{i.code:24} {i.file:24} {i.message}")
    else:
        print("OK: no issues found.")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
