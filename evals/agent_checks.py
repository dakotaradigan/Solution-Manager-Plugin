"""Agent-specific checks, on top of the handoff checker.

The handoff checker says whether a file is well formed and traceable. These
checks say whether an agent did its job on a known input:

- research-agent: every input file is a source, every source path exists,
  every source is used, and there are enough findings.
- roadmap-agent: KPIs have targets, the backlog has real choices, and the
  pick is a backlog item.

Used by run_evals.py (on hand-written reference outputs) and by
run_agent_evals.py (on live agent runs).
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "plugins" / "agentic-pm" / "scripts"))
import check_handoffs as ch  # noqa: E402

MIN_FINDINGS = 3
MIN_BACKLOG = 2
INPUT_SUFFIXES = {".md", ".txt", ".csv"}


def check_research(feature_dir, project_root, inputs_dir):
    """Check an Evidence Pack against the input folder it was built from."""
    feature_dir, project_root, inputs_dir = Path(feature_dir), Path(project_root), Path(inputs_dir)
    issues = [i for i in ch.check_feature(feature_dir)]
    pack = (feature_dir / "evidence-pack.md").read_text()
    header, rows = ch.parse_table(ch.section(pack, "Sources"))
    listed = {}
    for row in rows:
        loc = (ch.column(header, row, "Location") or "").strip()
        listed[row[0]] = loc
        if not (project_root / loc).is_file():
            issues.append(ch.Issue("SOURCE_PATH_MISSING", "evidence-pack.md", f"{row[0]} points to '{loc}', which does not exist."))
    wanted = {str(p.relative_to(project_root)) for p in inputs_dir.rglob("*") if p.suffix in INPUT_SUFFIXES and p.is_file()}
    for missing in sorted(wanted - set(listed.values())):
        issues.append(ch.Issue("INPUT_NOT_COVERED", "evidence-pack.md", f"Input '{missing}' is not listed as a source."))
    findings = ch.section(pack, "Findings")
    used = set(re.findall(r"SRC-\d+", findings))
    for sid in sorted(set(listed) - used):
        issues.append(ch.Issue("SOURCE_UNUSED", "evidence-pack.md", f"{sid} is listed but no finding cites it."))
    if len(re.findall(r"\*\*E-\d+\*\*", findings)) < MIN_FINDINGS:
        issues.append(ch.Issue("TOO_FEW_FINDINGS", "evidence-pack.md", f"Fewer than {MIN_FINDINGS} findings."))
    return issues


def check_roadmap(feature_dir):
    """Check an Outcome Contract for real choices and a valid pick."""
    feature_dir = Path(feature_dir)
    issues = [i for i in ch.check_feature(feature_dir)]
    contract = (feature_dir / "outcome-contract.md").read_text()
    header, rows = ch.parse_table(ch.section(contract, "KPIs"))
    for row in rows:
        if not (ch.column(header, row, "Target") or "").strip():
            issues.append(ch.Issue("KPI_NO_TARGET", "outcome-contract.md", f"{row[0]} has no target."))
    header, rows = ch.parse_table(ch.section(contract, "Ranked backlog"))
    items = [(ch.column(header, r, "Item") or "").strip() for r in rows]
    if len(items) < MIN_BACKLOG:
        issues.append(ch.Issue("TOO_FEW_ITEMS", "outcome-contract.md", f"Fewer than {MIN_BACKLOG} backlog items to choose from."))
    picked = ch.section(contract, "Picked feature")
    if not any(item and item in picked for item in items):
        issues.append(ch.Issue("PICK_NOT_IN_BACKLOG", "outcome-contract.md", "'Picked feature' does not name a backlog item."))
    return issues
