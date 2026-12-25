#!/usr/bin/env python3
"""Check the handoff artifacts of one feature against the Agentic-PM rules.

Usage:
    check_handoffs.py <feature-dir> [--json]
    check_handoffs.py --lint-templates
    check_handoffs.py --version <feature-dir>
    check_handoffs.py --summary <feature-dir>
    check_handoffs.py --stages <features-dir> [--json]

A feature dir holds the handoff files for one feature, for example
product/features/onboarding-checklist/. Every file is optional, but a file
that is present must be complete, must trace to its upstream files, and must
respect the gates. Exit code is 0 when there are no issues, 1 otherwise.

content_rules.py checks what the product files say: proofs, numbers, testable
stories. --version prints the version that a GO at Gate A approves. --summary checks
summary.md, the page for other people. An old page never stops the work on a feature.

--stages reads every feature folder and reports its stage, whether it is
closed, and the next step. It derives everything from the files, so
product/funnel.md can be rebuilt from it at any time.

Standard library only, so it runs anywhere Python 3.9+ runs.
"""

import json
import re
import sys
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from pathlib import Path

import content_rules  # it imports this module too, so use it only inside functions
import production_checks  # the same
import test_set  # the same

TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "references" / "handoffs"

# The handoff chain, in pipeline order. Gate A approves the finished slice, Gate B the finished build.
# metrics-baseline is optional: a feature can start at the Evidence Pack.
CHAIN = [
    "metrics-baseline",
    "evidence-pack",
    "outcome-contract",
    "option-assessment",
    "product-slice",
    "gate-a-decision",
    "delivery-evidence",
    "gate-b-decision",
    "engineering-handoff",
]

DECISIONS = {
    "gate-a-decision": ("Decision", {"PENDING", "GO", "NO-GO", "REWORK"}),
    "delivery-evidence": ("Verdict", {"PENDING", "READY", "HOLD"}),
    "gate-b-decision": ("Decision", {"PENDING", "HAND-OFF", "ANOTHER-ROUND", "PIVOT", "STOP"}),
    "engineering-handoff": ("Answer", {"PENDING", "MERGED", "CHANGES"}),
}

# Files that only a person decides, and the section that names the person.
SIGNED = {"gate-a-decision": "Decided by", "gate-b-decision": "Decided by", "engineering-handoff": "Engineers' answer"}
PR_TEXT = "handoff/pr-description.md"

# The step that writes each file. QA adds to the file that develop starts.
STEP_OF = {"metrics-baseline": "analytics", "evidence-pack": "research", "outcome-contract": "roadmap",
           "option-assessment": "prototype", "product-slice": "spec", "delivery-evidence": "develop"}

# A slice that passed Gate A before 3.0.0-alpha.10 does not have all of these sections.
NEW_IN_SLICE = ("Measurement", "Privacy and security", "Rollout", "Cost", "Test set")

# A slice with this section starts from a ready spec or a small change. It holds the proof, the KPIs and the guardrails itself.
SHORT = "Short path"
SKIPPED = ("evidence-pack", "outcome-contract", "option-assessment")

SCORE_TOLERANCE = 0.01
NO_EVIDENCE_MAX_CONFIDENCE = 0.25
TODAY = date.today()
DAYS = {"day": 1, "week": 7, "month": 30}
JUDGE_AFTER_DAYS = 28  # when the slice does not say it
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


def check_structure(name, text, approved, issues):
    fname = f"{name}.md"
    fm = parse_front_matter(text)
    if fm is None:
        issues.append(Issue("MISSING_FRONT_MATTER", fname, "No front matter block at the top."))
        return
    if fm.get("artifact") != name:
        issues.append(Issue("WRONG_ARTIFACT", fname, f"Front matter says artifact '{fm.get('artifact')}'."))
    for title in headings(load_template(name)):
        if title not in headings(text) and not (approved and title in NEW_IN_SLICE):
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


def kpi_source(docs):
    """The text with the KPIs and guardrails: the Outcome Contract, or the slice itself on the short path."""
    return docs.get("outcome-contract") or docs.get("product-slice", "")


def check_upstream(name, text, present, issues):
    fm = parse_front_matter(text) or {}
    skipped = SKIPPED if section(present.get("product-slice", ""), SHORT) else ()
    for up in fm.get("upstream", []) or []:
        if up.removesuffix(".md") not in present and up.removesuffix(".md") not in skipped:
            issues.append(Issue("MISSING_UPSTREAM", f"{name}.md", f"Upstream file '{up}' does not exist."))


def check_score_table(text, title, fname, issues, label_col, ranked):
    """Check reach, bands, confidence and score math in a scoring table. Return the row count."""
    header, rows = parse_table(section(text, title))
    scores = []
    for row in rows:
        label = column(header, row, label_col) or "?"
        reach = first_number(column(header, row, "Reach") or "100")  # there was no Reach before 3.0.0-alpha.6
        cost = first_number(column(header, row, "Cost"))
        ttm = first_number(column(header, row, "Time to market"))
        value = first_number(column(header, row, "Value"))
        conf = first_number(column(header, row, "Confidence"))
        score = first_number(column(header, row, "Score"))
        bad = False
        if reach is None or not 0 < reach <= 100:
            issues.append(Issue("BAD_REACH", fname, f"'{label}': Reach must be a percentage of the users, got {column(header, row, 'Reach')!r}."))
            bad = True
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
        most = content_rules.JUDGED_MAX_CONFIDENCE if content_rules.JUDGED in column(header, row, "Confidence") else NO_EVIDENCE_MAX_CONFIDENCE
        if evidence_cell is not None and not ids(r"E-\d+", evidence_cell) and conf > most:
            issues.append(Issue("UNEVIDENCED_CONFIDENCE", fname, f"'{label}': no evidence cited, so Confidence can be at most {most}."))
        expected = reach / 100 * value * conf / (cost + ttm)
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


def field(text, title, label):
    """The value of a '- label: value' line in the '## title' section, or ''."""
    match = re.search(r"^- " + label + r":(.*)$", section(text, title), re.M)
    return match.group(1).strip() if match else ""


def iso_date(text):
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def bullets(text, title):
    """The filled-in bullets of a section, without 'None'."""
    lines = [l.strip()[2:].strip() for l in section(text, title).splitlines() if l.strip().startswith("- ")]
    return [l for l in lines if l and l.lower().rstrip(".") not in ("none", "pending")]


def check_signatures(docs, issues):
    for name, title in SIGNED.items():
        text = docs.get(name)
        if text is None:
            continue
        fname, label = f"{name}.md", DECISIONS[name][0]
        fm = parse_front_matter(text) or {}
        if name != "engineering-handoff" and fm.get("written_by") != "human":
            issues.append(Issue("GATE_SIGNED_BY_AGENT", fname,
                                f"A gate must be written by a human, not '{fm.get('written_by')}'."))
        if decision_value(text, label) in (None, "PENDING"):
            continue
        who = field(text, title, "Name")
        if not who or who.lower() == "pending":
            issues.append(Issue("GATE_UNSIGNED", fname, f"'{label}:' is set but '{title}' names no person."))
        elif is_agent_name(who):
            issues.append(Issue("GATE_SIGNED_BY_AGENT", fname, f"Only a person can decide this, not '{who}'."))
        if name == "gate-a-decision" and decision_value(text, "Decision") == "REWORK" and not rework_target(text):
            issues.append(Issue("REWORK_NO_TARGET", fname,
                                "REWORK needs the line '- Rework: slice' or '- Rework: option' under Conditions."))


def check_traces(docs, issues):
    if "metrics-baseline" in docs:
        check_baseline(docs["metrics-baseline"], docs, issues)
        if "evidence-pack" in docs and "metrics-baseline.md" not in section(docs["evidence-pack"], "Sources"):
            issues.append(Issue("BASELINE_NOT_USED", "evidence-pack.md", "metrics-baseline.md exists but is not a source."))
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
    evidence |= ids(r"\*\*(E-\d+)\*\*", section(docs.get("product-slice", ""), SHORT))
    contract = docs.get("outcome-contract", "")
    kpis = {row[0] for row in parse_table(section(kpi_source(docs), "KPIs"))[1] if row}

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
        if not field(text, "Build", "Branch"):
            issues.append(Issue("NO_BRANCH", "delivery-evidence.md",
                                "'- Branch:' is empty. Name the branch, or 'n/a: <reason>' when there is no repository."))
        if not field(text, "Build", "Commit"):
            issues.append(Issue("NO_COMMIT", "delivery-evidence.md",
                                "'- Commit:' is empty. Name the commit these results belong to, or 'n/a: <reason>'."))
        if not field(text, "Build", "Feature switch"):
            issues.append(Issue("NO_SWITCH", "delivery-evidence.md",
                                "'- Feature switch:' is empty. Name it and its default, or 'n/a: <reason>'."))
        for row in rows:
            result = (column(header, row, "Result") or "").strip().lower()
            label = row[0] if row else "?"
            if result not in ("pass", "fail", "pending"):
                issues.append(Issue("BAD_RESULT", "delivery-evidence.md",
                                    f"{label} has result '{result or 'blank'}'. Use pass, fail or pending."))
            elif result == "pending" and verdict in ("READY", "HOLD"):
                issues.append(Issue("RESULT_NOT_VERIFIED", "delivery-evidence.md",
                                    f"Verdict is {verdict} but {label} is still pending."))
        if verdict == "READY":
            for failed in re.findall(r"(\d+)\s+failed", section(text, "Test results")):
                if int(failed) > 0:
                    issues.append(Issue("READY_WITH_FAILURES", "delivery-evidence.md",
                                        f"Verdict is READY but Test results report {failed} failed."))
            for row in rows:
                result = (column(header, row, "Result") or "").strip().lower()
                if result == "fail":
                    issues.append(Issue("READY_WITH_FAILURES", "delivery-evidence.md",
                                        f"Verdict is READY but {row[0] if row else '?'} has result '{result or 'blank'}'."))


GUARD_MAX = re.compile(r"(not above|at most|max(?:imum)?|no more than|<=|≤|below|under)\s*(-?\d+(?:\.\d+)?)", re.I)
GUARD_MIN = re.compile(r"(not below|at least|min(?:imum)?|no less than|>=|≥|above|over)\s*(-?\d+(?:\.\d+)?)", re.I)


def amount(cell):
    """The number that a cell starts with, also with a currency sign and thousands commas. None if there is none."""
    match = re.match(r"\s*[€$£]?\s*(-?\d[\d,]*(?:\.\d+)?)", cell or "")
    return float(match.group(1).replace(",", "")) if match else None


def target_check(baseline, target_text):
    """A function that says if a number is on the good side of the target, or None for a target in words."""
    base, target = amount(baseline), amount(target_text)
    hi, lo = GUARD_MAX.search(target_text), GUARD_MIN.search(target_text)
    if hi or lo:
        limit = float((hi or lo).group(2))
        return (lambda x: x <= limit) if hi else (lambda x: x >= limit)
    if target is None:
        return None
    return (lambda x: x >= target) if base is None or target >= base else (lambda x: x <= target)


def check_baseline(text, docs, issues):
    """Metrics are named, and Met agrees with the whole range of each number, not only with its middle."""
    fname = "metrics-baseline.md"
    if not parse_table(section(text, "Metrics"))[1]:
        issues.append(Issue("NO_METRICS", fname, "The metrics baseline has no metrics."))
    header, rows = parse_table(section(text, "Last cycle's targets"))
    ranged = "Range" in header
    if rows and not ranged and "evidence-pack" not in docs:  # there was no Range before 3.0.0-alpha.7
        issues.append(Issue("NO_RANGE", fname, "The targets have no Range column. Write the range that kpi_window.py gives, or 'too early'."))
    for row in rows:
        met = (column(header, row, "Met") or "").strip().lower()
        now, target_text = amount(column(header, row, "Now")), column(header, row, "Target") or ""
        if met not in ("yes", "no", "unknown", "too early") or (met == "unknown") != (now is None):
            issues.append(Issue("BAD_MET", fname, f"{row[0]}: Met is '{met or 'blank'}'. Use yes, no or too early, or unknown when there is no value."))
            continue
        good = target_check(column(header, row, "Baseline"), target_text)
        if now is None or good is None:  # a target in words: a person judges it
            continue
        ends = [now]
        if ranged:
            ends = [amount(end) for end in (column(header, row, "Range") or "").split(" to ")]
            if len(ends) != 2 or None in ends:
                ends = None
            elif not ends[0] <= now <= ends[1]:
                issues.append(Issue("BAD_RANGE", fname, f"{row[0]}: {now:g} is not in its range, {column(header, row, 'Range')}."))
                continue
        sides = {good(end) for end in ends} if ends else {True, False}
        expected = "too early" if len(sides) == 2 else "yes" if sides == {True} else "no"
        if expected != met:
            why = f"{column(header, row, 'Range')} against '{target_text.strip()}'" if ranged else f"{now:g} now against '{target_text.strip()}'"
            issues.append(Issue("MET_MISMATCH", fname, f"{row[0]}: {why} means Met is {expected}, not {met}."))


def load(feature_dir):
    """The handoff files of a feature: name to text."""
    paths = {name: Path(feature_dir) / f"{name}.md" for name in CHAIN}
    return {name: read(path) for name, path in paths.items() if path.exists()}


def last_cycle(feature_dir):
    """The folder of cycle n-1, or None."""
    folder = Path(feature_dir).resolve()
    return next((d for d in folder.parent.glob("*") if next_cycle_name(d.name) == folder.name), None)


def check_last_cycle(feature_dir, docs, issues):
    """The baseline of cycle n reports on every KPI and guardrail that cycle n-1 took live."""
    earlier = last_cycle(feature_dir)
    if earlier is None or "metrics-baseline" not in docs or feature_stage(earlier)["decision"] != "MERGED":
        return
    reported = {row[0] for row in parse_table(section(docs["metrics-baseline"], "Last cycle's targets"))[1] if row}
    for title in ("KPIs", "Guardrails"):
        for row in parse_table(section(kpi_source(load(earlier)), title))[1]:
            if row[0] not in reported:
                issues.append(Issue("KPI_NOT_REVIEWED", "metrics-baseline.md", f"{row[0]} of '{earlier.name}' has no result."))


def check_gates(docs, issues):
    evidence, gate_b, handoff = docs.get("delivery-evidence"), docs.get("gate-b-decision"), docs.get("engineering-handoff")
    if evidence is not None:
        gate = docs.get("gate-a-decision")
        if gate is None:
            issues.append(Issue("GATE_A_MISSING", "gate-a-decision.md",
                                "Delivery evidence exists but there is no Gate A decision record."))
        elif decision_value(gate, "Decision") != "GO":
            issues.append(Issue("GATE_A_NOT_GO", "gate-a-decision.md",
                                "Build work exists but Gate A did not say GO."))
    if gate_b is not None:
        if evidence is not None and decision_value(evidence, "Verdict") != "READY":
            issues.append(Issue("GATE_B_BEFORE_READY", "gate-b-decision.md",
                                "Gate B exists but QA did not give the verdict READY."))
        if decision_value(gate_b, "Decision") in ("ANOTHER-ROUND", "PIVOT") and not bullets(gate_b, "What to change"):
            issues.append(Issue("NO_FOCUS", "gate-b-decision.md",
                                "ANOTHER-ROUND or PIVOT needs at least one point under 'What to change'."))
    if handoff is not None:
        if gate_b is not None and decision_value(gate_b, "Decision") != "HAND-OFF":
            issues.append(Issue("HANDOFF_BEFORE_GATE_B", "engineering-handoff.md",
                                "A handoff exists but Gate B did not say HAND-OFF."))
        for label in ("Branch", "Commit"):
            built, handed = (field(d, s, label) for d, s in ((evidence or "", "Build"), (handoff, "Take the branch")))
            if evidence is not None and built != handed:
                issues.append(Issue("HANDOFF_MISMATCH", "engineering-handoff.md",
                                    f"{label} is '{handed}', but QA verified '{built}'."))
        live = field(handoff, "Engineers' answer", "Live since")
        if live.lower() not in ("", "pending", "never") and iso_date(live) is None:
            issues.append(Issue("BAD_DATE", "engineering-handoff.md", f"Live since is '{live}'. Use YYYY-MM-DD, pending or never."))
        if decision_value(handoff, "Answer") == "CHANGES" and not bullets(handoff, "Comments from engineers"):
            issues.append(Issue("NO_COMMENTS", "engineering-handoff.md",
                                "Answer is CHANGES but 'Comments from engineers' is empty."))


def company_skills(text):
    """The names in the `company_skills:` list at the top of a file."""
    names = (parse_front_matter(text) or {}).get("company_skills") or []
    return [n.strip("`\"' ") for n in (names if isinstance(names, list) else [names])]


def listed_skills(team_context, step):
    """The skills that the team lists for a step, for example '- qa: acme-qa:test-standards'."""
    names = [n.strip("` ") for n in field(team_context, "Company skills", step).split(",")]
    return [n for n in names if n and n.lower() != "none"]


def check_company_skills(feature_dir, docs, issues):
    """The step that ran last followed every skill that the team lists for it.

    Only the last step counts, because the team can add a skill while older steps are done.
    """
    team = feature_dir.resolve().parent.parent / "team-context.md"
    done = [n for n in CHAIN if n in docs and not (n in SIGNED and decision_value(docs[n], DECISIONS[n][0]) == "PENDING")]
    if not team.is_file() or not done or done[-1] not in STEP_OF:
        return
    last = done[-1]
    steps = [STEP_OF[last]]
    if last == "delivery-evidence" and decision_value(docs[last], "Verdict") != "PENDING":
        steps.append("qa")
    for step in steps:
        for name in listed_skills(read(team), step):
            if name not in company_skills(docs[last]):
                issues.append(Issue("COMPANY_SKILL_NOT_USED", f"{last}.md",
                                    f"The team lists the skill '{name}' for {step}, but this work did not follow it."))


def check_pr_text(feature_dir, docs, issues):
    path = feature_dir / PR_TEXT
    if not path.is_file():
        issues.append(Issue("NO_PR_TEXT", PR_TEXT, "The handoff has no PR description."))
        return
    text = read(path)
    if "{{" in text:
        issues.append(Issue("PLACEHOLDER", PR_TEXT, "Template placeholders '{{...}}' are not filled in."))
    for name in company_skills(docs.get("delivery-evidence", "")):
        if name not in text:
            issues.append(Issue("SKILL_NOT_IN_PR", PR_TEXT, f"The agents followed '{name}', but the PR description does not say so."))
    checks = feature_dir / production_checks.FILE
    if checks.is_file():
        score, missing = field(read(checks), "Build", "Score"), [row["ID"] for row in production_checks.open_checks(read(checks)) if row["ID"] not in text]
        if score not in text or missing:
            issues.append(Issue("CHECKS_NOT_IN_PR", PR_TEXT, f"Say '{score}'" + (f" and name what is open: {', '.join(missing)}." if missing else ".")))


def check_feature(feature_dir):
    global FEATURE_SLUG
    feature_dir = Path(feature_dir)
    FEATURE_SLUG = feature_dir.name
    docs, issues = load(feature_dir), []
    if not docs:
        return [Issue("NO_ARTIFACTS", str(feature_dir), "No handoff files found.")]
    for name, text in docs.items():
        check_structure(name, text, "gate-a-decision" in docs, issues)
        check_upstream(name, text, docs, issues)
    if "outcome-contract" in docs:
        check_contract(docs["outcome-contract"], issues)
    if "option-assessment" in docs:
        check_options(docs, issues)
    check_signatures(docs, issues)
    check_traces(docs, issues)
    check_gates(docs, issues)
    check_last_cycle(feature_dir, docs, issues)
    check_company_skills(feature_dir, docs, issues)
    content_rules.check(feature_dir, docs, issues)
    test_set.check(feature_dir, docs, issues)
    production_checks.check(feature_dir, docs, issues)
    if "engineering-handoff" in docs:
        check_pr_text(feature_dir, docs, issues)
    return issues


# (last file, decision) -> (stage, who acts next, next step). This table is the only
# place that says what comes next. /start and /status show it as it is.
NEXT_STEP = {
    None: ("new", "Product Lead", "Run /agentic-pm:research {slug} to build the Evidence Pack"),
    "metrics-baseline": ("new", "Product Lead", "Run /agentic-pm:research {slug} to build the Evidence Pack from the metrics and your other sources"),
    ("metrics-baseline", "TOO EARLY"): ("new", "Product Lead", "Too early to judge every KPI. Run /agentic-pm:analytics {slug} again when there is more data"),
    ("metrics-baseline", "DONE"): ("closed", "Product Lead", "Closed. The result is in metrics-baseline.md"),
    "evidence-pack": ("sensed", "Product Lead", "Run /agentic-pm:roadmap {slug} to set KPIs and score the backlog"),
    "outcome-contract": ("framed", "Product Lead", "Run /agentic-pm:prototype {slug} to compare the options"),
    "option-assessment": ("compared", "Architect", "Run /agentic-pm:spec {slug} to write the Product Slice"),
    "product-slice": ("defined", "Product Lead", "Run /agentic-pm:gate-a {slug} to decide GO, NO-GO or REWORK"),
    ("outcome-contract", "DRAFT"): ("sensed", "Product Lead", "Run /agentic-pm:roadmap {slug} to confirm the KPIs and the pick"),
    ("option-assessment", "DRAFT"): ("framed", "Product Lead", "Run /agentic-pm:prototype {slug} to confirm the chosen option"),
    ("gate-a-decision", "PENDING"): ("gate-a", "Product Lead", "Run /agentic-pm:gate-a {slug} to decide GO, NO-GO or REWORK"),
    ("gate-a-decision", "CHANGED"): ("gate-a", "Product Lead", "The files changed after GO. Run /agentic-pm:gate-a {slug} to decide again"),
    ("gate-a-decision", "GO"): ("building", "Engineer", "Run /agentic-pm:develop {slug} to build the slice on a branch"),
    ("gate-a-decision", "REWORK"): ("compared", "Architect", "Run /agentic-pm:spec {slug} to rework the slice"),
    ("gate-a-decision", "REWORK OPTION"): ("framed", "Product Lead", "Run /agentic-pm:prototype {slug} to rework the option"),
    ("gate-a-decision", "NO-GO"): ("closed", "Product Lead", "Closed at Gate A. Run /agentic-pm:roadmap {slug} to pick the next backlog item"),
    ("delivery-evidence", "PENDING"): ("building", "Engineer", "Run /agentic-pm:qa {slug} to verify the build"),
    ("delivery-evidence", "HOLD"): ("building", "Engineer", "Run /agentic-pm:develop {slug} to fix the failed results"),
    ("delivery-evidence", "READY"): ("verified", "Product Lead", "Run /agentic-pm:gate-b {slug} to decide if engineers get it"),
    ("gate-b-decision", "PENDING"): ("gate-b", "Product Lead", "Run /agentic-pm:gate-b {slug} to decide if engineers get it"),
    ("gate-b-decision", "HAND-OFF"): ("handoff", "Engineer", "Run /agentic-pm:handoff {slug} to pack the branch for engineers"),
    ("gate-b-decision", "ANOTHER-ROUND"): ("building", "Engineer", "Run /agentic-pm:develop {slug} to make the changes from Gate B"),
    ("gate-b-decision", "PIVOT"): ("gate-b", "Product Lead", "Run /agentic-pm:research {next} to start the next cycle"),
    ("gate-b-decision", "STOP"): ("closed", "Product Lead", "Closed at Gate B. The learnings are sources for new research"),
    ("engineering-handoff", "PENDING"): ("with-engineers", "Engineer", "An engineer pushes the branch, reviews it and goes live. Then run /agentic-pm:handoff {slug} to record the answer"),
    ("engineering-handoff", "CHANGES"): ("building", "Engineer", "Run /agentic-pm:develop {slug} to make the changes that engineers asked for"),
    ("engineering-handoff", "MERGED"): ("with-engineers", "Engineer", "Engineers merged it. When users have it, run /agentic-pm:handoff {slug} to record the date"),
    ("engineering-handoff", "LIVE"): ("live", "Product Lead", "Users have it. The KPIs can answer on {date}. Then run /agentic-pm:analytics {next}"),
    ("engineering-handoff", "DUE"): ("live", "Product Lead", "Did the KPIs move? They can answer since {date}. Run /agentic-pm:analytics {next}"),
    ("engineering-handoff", "NEVER"): ("closed", "Product Lead", "Closed. Users never got it"),
}

# A person confirms these two files before the next agent uses them.
CONFIRMED_FILES = ("outcome-contract", "option-assessment")
# With the engineers, live or closed. A later change to the slice does not reopen Gate A.
SETTLED = (("engineering-handoff", "PENDING"), ("engineering-handoff", "MERGED"), ("gate-b-decision", "PIVOT"), ("gate-b-decision", "STOP"))


def next_cycle_name(slug):
    match = re.fullmatch(r"(.*)-(\d+)", slug)
    base, n = (match.group(1), int(match.group(2))) if match else (slug, 1)
    return f"{base}-{n + 1}"


def judge_on(feature_dir):
    """The day on which the KPIs of a live feature can answer, or None when users do not have it."""
    path, slice_ = Path(feature_dir) / "engineering-handoff.md", Path(feature_dir) / "product-slice.md"
    live = iso_date(field(read(path), "Engineers' answer", "Live since")) if path.exists() else None
    wait = re.search(r"(\d+) (day|week|month)", field(read(slice_), "Rollout", "Judge after") if slice_.exists() else "")
    return live and live + timedelta(days=int(wait.group(1)) * DAYS[wait.group(2)] if wait else JUDGE_AFTER_DAYS)


def after_merge(feature_dir, text):
    if field(text, "Engineers' answer", "Live since").lower() == "never":
        return "NEVER"
    day = judge_on(feature_dir)
    return "MERGED" if day is None else "LIVE" if TODAY < day else "DUE"


def feature_stage(feature_dir):
    """Derive a feature's stage, closed flag and next step from its files, and from today's date after a go-live."""
    feature_dir = Path(feature_dir)
    last, decision, text = None, None, ""
    if (feature_dir / "gate-b-review.md").exists():  # the last file of version 2
        return {"feature": feature_dir.name, "last_file": "gate-b-review", "decision": None,
                "stage": "closed", "closed": True, "who": "Product Lead", "next_step": "Finished with Agentic-PM 2"}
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
    elif key == "metrics-baseline" and (parse_front_matter(text) or {}).get("status") == "done":
        key = (last, "DONE")
    elif key == "metrics-baseline" and any("too early" in row for row in parse_table(section(text, "Last cycle's targets"))[1]):
        key = (last, "TOO EARLY")
    gate = feature_dir / "gate-a-decision.md"
    if key not in SETTLED and gate.exists() and content_rules.changed_after_go(feature_dir, read(gate)):
        key = ("gate-a-decision", "CHANGED")
    if key == ("engineering-handoff", "MERGED"):
        key = (last, after_merge(feature_dir, text))
    stage, who, step = NEXT_STEP.get(key, ("unknown", "Product Lead", f"Fix {last}.md: its decision line is missing or invalid"))
    nxt = next_cycle_name(feature_dir.name)
    step = step.replace("{slug}", feature_dir.name).replace("{next}", nxt).replace("{date}", str(judge_on(feature_dir)))
    closed = stage == "closed"
    if decision in ("PIVOT", "MERGED") and (feature_dir.parent / nxt).is_dir():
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
    if len(args) == 2 and args[0] == "--version":
        print(content_rules.version(args[1]))
        return 0
    if args == ["--lint-templates"]:
        issues = lint_templates()
    elif len(args) == 2 and args[0] == "--summary":
        issues = content_rules.check_summary(args[1])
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
