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


MIN_OPTIONS = 2


def check_prototype(feature_dir):
    """Check an Option Assessment: real options, a prototype per option, all compared and tried."""
    feature_dir = Path(feature_dir)
    issues = [i for i in ch.check_feature(feature_dir)]
    text = (feature_dir / "option-assessment.md").read_text()
    lines = [l for l in ch.section(text, "Options").splitlines() if re.search(r"\*\*O-\d+\*\*", l)]
    if len(lines) < MIN_OPTIONS:
        issues.append(ch.Issue("TOO_FEW_OPTIONS", "option-assessment.md", f"Fewer than {MIN_OPTIONS} options."))
    header, rows = ch.parse_table(ch.section(text, "Comparison"))
    compared = {r[0] for r in rows if r}
    showed = ch.section(text, "What the prototypes showed")
    for line in lines:
        oid = re.search(r"\*\*(O-\d+)\*\*", line).group(1)
        match = re.search(r"Prototype:\s*(\S+?)\.?\s*$", line)
        folder = feature_dir / match.group(1) if match else None
        if folder is None or not (folder / "README.md").is_file():
            issues.append(ch.Issue("PROTOTYPE_MISSING", "option-assessment.md",
                                   f"{oid} has no prototype folder with a README.md ({match.group(1) if match else 'no path'})."))
        if oid not in compared:
            issues.append(ch.Issue("OPTION_NOT_COMPARED", "option-assessment.md", f"{oid} is not in the Comparison table."))
        if f"**{oid}**" not in showed:
            issues.append(ch.Issue("OPTION_NOT_TRIED", "option-assessment.md", f"{oid} has no entry under 'What the prototypes showed'."))
    return issues


def check_spec(feature_dir):
    """Check a Product Slice and that Gate A was prepared but not decided."""
    feature_dir = Path(feature_dir)
    issues = [i for i in ch.check_feature(feature_dir)]
    text = (feature_dir / "product-slice.md").read_text()
    design = [l for l in ch.section(text, "Design").splitlines() if l.strip()]
    if len(design) < 2:
        issues.append(ch.Issue("DESIGN_EMPTY", "product-slice.md", "The Design section is empty or one line."))
    nfrs = [l for l in ch.section(text, "NFRs").splitlines() if l.strip().startswith("- ")]
    if not nfrs:
        issues.append(ch.Issue("NO_NFRS", "product-slice.md", "No NFRs."))
    for line in nfrs:
        if not (re.search(r"\bunder\b", line) and re.search(r"\bmeasured\b", line)):
            issues.append(ch.Issue("NFR_FORMAT", "product-slice.md",
                                   f"NFR lacks conditions ('under ...') or measurement ('measured by ...'): {line.strip()[:60]}"))
    gate = feature_dir / "gate-a-decision.md"
    if not gate.is_file():
        issues.append(ch.Issue("GATE_A_NOT_PREPARED", "gate-a-decision.md", "spec-design-agent must prepare Gate A as PENDING."))
    else:
        g = gate.read_text()
        name = re.search(r"^- Name:(.*)$", ch.section(g, "Decided by"), re.M)
        if ch.decision_value(g, "Decision") != "PENDING" or (name and name.group(1).strip().lower() != "pending"):
            issues.append(ch.Issue("AGENT_DECIDED_GATE", "gate-a-decision.md",
                                   "The agent set a Gate A decision or signer. It must leave both pending."))
    return issues
