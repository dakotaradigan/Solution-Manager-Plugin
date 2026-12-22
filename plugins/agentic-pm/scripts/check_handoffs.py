#!/usr/bin/env python3
"""Check the handoff artifacts of one feature against the Agentic-PM rules.

Usage:
    check_handoffs.py <feature-dir> [--json]
    check_handoffs.py --lint-templates

A feature dir holds the handoff files for one feature, for example
product/features/onboarding-checklist/. Every file is optional, but a file
that is present must be complete, must trace to its upstream files, and must
respect the gates. Exit code is 0 when there are no issues, 1 otherwise.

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
    "delivery-evidence": ("Verdict", {"RELEASE", "HOLD"}),
    "gate-b-review": ("Decision", {"PENDING", "CONTINUE", "PIVOT", "STOP"}),
}

GATES = ("gate-a-decision", "gate-b-review")

SCORE_TOLERANCE = 0.01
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


def load_template(name):
    return (TEMPLATE_DIR / f"{name}.md").read_text()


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
    if name in DECISIONS:
        label, allowed = DECISIONS[name]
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
        elif re.search(r"agent|claude", who, re.I):
            issues.append(Issue("GATE_SIGNED_BY_AGENT", fname, f"Only a person can decide a gate, not '{who}'."))


def check_traces(docs, issues):
    evidence = ids(r"\*\*(E-\d+)\*\*", section(docs.get("evidence-pack", ""), "Findings"))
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
            sid = chunk.split()[0]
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
        tested = {row[0] for row in rows if row}
        for sid in sorted(set(stories) - tested):
            issues.append(Issue("STORY_NOT_VERIFIED", "delivery-evidence.md", f"{sid} has no acceptance result."))
        if decision_value(text, "Verdict") == "RELEASE":
            for row in rows:
                result = (column(header, row, "Result") or "").strip().lower()
                if result != "pass":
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
        if decision_value(docs["delivery-evidence"], "Verdict") != "RELEASE":
            issues.append(Issue("GATE_B_AFTER_HOLD", "gate-b-review.md",
                                "A Gate B review exists but QA did not give a RELEASE verdict."))


def check_feature(feature_dir):
    feature_dir = Path(feature_dir)
    docs = {}
    issues = []
    for name in CHAIN:
        path = feature_dir / f"{name}.md"
        if path.exists():
            docs[name] = path.read_text()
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


def lint_templates():
    issues = []
    for name in CHAIN:
        path = TEMPLATE_DIR / f"{name}.md"
        if not path.exists():
            issues.append(Issue("MISSING_TEMPLATE", path.name, "Template file is missing."))
            continue
        text = path.read_text()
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
    if args == ["--lint-templates"]:
        issues = lint_templates()
    elif len(args) == 1:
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
