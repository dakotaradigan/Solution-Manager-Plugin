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

# The handoff chain, in pipeline order.
CHAIN = [
    "evidence-pack",
    "outcome-contract",
    "option-assessment",
    "gate-a-decision",
    "product-slice",
    "delivery-evidence",
    "gate-b-review",
]

DECISIONS = {
    "gate-a-decision": ("Decision", {"GO", "NO-GO", "REWORK"}),
    "delivery-evidence": ("Verdict", {"RELEASE", "HOLD"}),
    "gate-b-review": ("Decision", {"CONTINUE", "PIVOT", "STOP"}),
}

SCORE_TOLERANCE = 0.01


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


def table_rows(body):
    """Return table rows (as lists of cells), skipping header and divider."""
    rows = []
    for line in body.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if all(re.fullmatch(r":?-+:?", c) for c in cells if c):
            continue
        rows.append(cells)
    return rows[1:] if rows else []  # drop header row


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


def check_upstream(name, text, present, issues):
    fm = parse_front_matter(text) or {}
    for up in fm.get("upstream", []) or []:
        if up.removesuffix(".md") not in present:
            issues.append(Issue("MISSING_UPSTREAM", f"{name}.md", f"Upstream file '{up}' does not exist."))


def check_scores(text, issues, fname):
    rows = table_rows(section(text, "Ranked backlog"))
    scores = []
    for cells in rows:
        if len(cells) < 8:
            continue
        try:
            cost, ttm, value, conf, score = (float(cells[i]) for i in (3, 4, 5, 6, 7))
        except ValueError:
            issues.append(Issue("SCORE_MISMATCH", fname, f"Row '{cells[1]}' has a non-numeric score field."))
            continue
        expected = value * conf / (cost + ttm)
        if abs(expected - score) > SCORE_TOLERANCE:
            issues.append(Issue("SCORE_MISMATCH", fname,
                                f"Row '{cells[1]}': score {score} but formula gives {expected:.2f}."))
        scores.append(score)
    if scores != sorted(scores, reverse=True):
        issues.append(Issue("RANK_ORDER", fname, "Ranked backlog is not sorted by score, highest first."))


def check_traces(docs, issues):
    evidence = ids(r"\*\*(E-\d+)\*\*", section(docs.get("evidence-pack", ""), "Findings"))
    kpis = {row[0] for row in table_rows(section(docs.get("outcome-contract", ""), "KPIs")) if row}

    if "outcome-contract" in docs and "evidence-pack" in docs:
        for cells in table_rows(section(docs["outcome-contract"], "Ranked backlog")):
            for ref in ids(r"E-\d+", cells[-1] if cells else ""):
                if ref not in evidence:
                    issues.append(Issue("UNKNOWN_EVIDENCE", "outcome-contract.md",
                                        f"Backlog item '{cells[1]}' cites {ref}, which is not in the Evidence Pack."))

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

    if "delivery-evidence" in docs and stories:
        tested = {row[0] for row in table_rows(section(docs["delivery-evidence"], "Acceptance results")) if row}
        for sid in sorted(set(stories) - tested):
            issues.append(Issue("STORY_NOT_VERIFIED", "delivery-evidence.md", f"{sid} has no acceptance result."))

    if "gate-b-review" in docs and kpis:
        reviewed = {row[0] for row in table_rows(section(docs["gate-b-review"], "KPI results")) if row}
        for kpi in sorted(kpis - reviewed):
            issues.append(Issue("KPI_NOT_REVIEWED", "gate-b-review.md", f"{kpi} from the Outcome Contract has no result."))


def check_gates(docs, issues):
    build_started = any(n in docs for n in ("product-slice", "delivery-evidence"))
    if build_started:
        gate = docs.get("gate-a-decision")
        if gate is None:
            issues.append(Issue("GATE_A_MISSING", "gate-a-decision.md",
                                "A Product Slice exists but there is no Gate A decision record."))
        elif decision_value(gate, "Decision") != "GO":
            issues.append(Issue("GATE_A_NOT_GO", "gate-a-decision.md",
                                "Build work exists but Gate A did not say GO."))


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
        check_scores(docs["outcome-contract"], issues, "outcome-contract.md")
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
            print(f"{i.code:20} {i.file:24} {i.message}")
    else:
        print("OK: no issues found.")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
