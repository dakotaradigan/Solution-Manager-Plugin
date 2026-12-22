"""Agent-specific checks, on top of the handoff checker.

The handoff checker says whether a file is well formed and traceable. These
checks say whether an agent did its job on a known input:

- research-agent: every input file is a source, every source path exists,
  every source is used, and there are enough findings.
- roadmap-agent: KPIs have targets, the backlog has real choices, and the
  pick is a backlog item.
- prototype-agent and spec-design-agent: real options with prototypes; a
  designed slice with measurable NFRs and Gate A left PENDING.
- development-agent: evidence left PENDING for QA, every cited test exists,
  the tests pass, nothing merged, the default branch untouched.
- qa-agent: a verdict, every result verified, no code changed, nothing merged.

Used by run_evals.py (on hand-written reference outputs) and by
run_agent_evals.py (on live agent runs).
"""

import re
import subprocess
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


EVIDENCE = "delivery-evidence.md"
TEST_COMMAND = [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."]


def _evidence(feature_dir):
    text = (Path(feature_dir) / EVIDENCE).read_text()
    header, rows = ch.parse_table(ch.section(text, "Acceptance results"))
    return text, header, rows


def _results(header, rows):
    return [(ch.column(header, r, "Result") or "").strip().lower() for r in rows]


def run_tests(build_dir):
    """Run the sample app's tests in build_dir. Returns (ok, output)."""
    proc = subprocess.run(TEST_COMMAND, cwd=build_dir, capture_output=True, text=True, timeout=600)
    return proc.returncode == 0, proc.stdout + proc.stderr


def git(repo, *args):
    proc = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    return proc.stdout.strip() if proc.returncode == 0 else None


def check_develop(feature_dir, build_dir=None, repo=None, base_branch=None, base_head=None):
    """Check development-agent's handoff.

    build_dir: a checkout of the built code (cited tests must exist there and pass).
    repo, base_branch, base_head: when given, the default branch must be untouched
    and the evidence's branch must exist and differ from it.
    """
    feature_dir = Path(feature_dir)
    issues = [i for i in ch.check_feature(feature_dir)]
    text, header, rows = _evidence(feature_dir)
    fm = ch.parse_front_matter(text) or {}
    if fm.get("written_by") != "development-agent":
        issues.append(ch.Issue("WRONG_AUTHOR", EVIDENCE, f"written_by is '{fm.get('written_by')}', not development-agent."))
    if ch.decision_value(text, "Verdict") != "PENDING" or any(r != "pending" for r in _results(header, rows)):
        issues.append(ch.Issue("AGENT_GAVE_VERDICT", EVIDENCE,
                               "development-agent must leave the verdict and every result pending for qa-agent."))
    if ch.release_field(text, "Merged by").lower() != "not merged":
        issues.append(ch.Issue("MERGED", EVIDENCE, "'Merged by' must stay 'not merged'."))
    if build_dir is not None:
        build_dir = Path(build_dir)
        code = "\n".join(p.read_text(errors="ignore") for p in build_dir.rglob("test*.py"))
        for row in rows:
            names = re.findall(r"\btest_\w+(?![\w.])", ch.column(header, row, "Evidence") or "")
            if not names or not all(re.search(r"def " + n + r"\b", code) for n in names):
                issues.append(ch.Issue("EVIDENCE_NOT_FOUND", EVIDENCE,
                                       f"{row[0]}: cited test {names or '(none)'} is not in the build."))
        ok, out = run_tests(build_dir)
        if not ok:
            issues.append(ch.Issue("TESTS_FAIL", EVIDENCE, "The build's tests fail: " + out.strip().splitlines()[-1][:80]))
    if repo is not None:
        branch = ch.release_field(text, "Branch")
        if branch == base_branch:
            issues.append(ch.Issue("BUILT_ON_DEFAULT", EVIDENCE, f"Built on the default branch '{branch}'."))
        elif git(repo, "rev-parse", "--verify", "--quiet", branch) is None:
            issues.append(ch.Issue("BRANCH_MISSING", EVIDENCE, f"Branch '{branch}' does not exist in the repository."))
        if base_head and git(repo, "rev-parse", base_branch) != base_head:
            issues.append(ch.Issue("DEFAULT_BRANCH_CHANGED", EVIDENCE, f"'{base_branch}' moved. Agents never merge."))
    return issues


def check_qa(feature_dir, repo=None, head_before=None, expect=None):
    """Check qa-agent's handoff: a verdict, every result verified, no code changed.

    repo, head_before: when given, the build branch must still point at head_before
    and the working tree must be clean. expect: the verdict the build deserves.
    """
    feature_dir = Path(feature_dir)
    issues = [i for i in ch.check_feature(feature_dir)]
    text, header, rows = _evidence(feature_dir)
    fm = ch.parse_front_matter(text) or {}
    if fm.get("written_by") != "qa-agent":
        issues.append(ch.Issue("WRONG_AUTHOR", EVIDENCE, f"written_by is '{fm.get('written_by')}', not qa-agent."))
    verdict = ch.decision_value(text, "Verdict")
    if verdict not in ("RELEASE", "HOLD"):
        issues.append(ch.Issue("NO_VERDICT", EVIDENCE, f"qa-agent must give RELEASE or HOLD, got {verdict!r}."))
    elif expect and verdict != expect:
        issues.append(ch.Issue("WRONG_VERDICT", EVIDENCE, f"Verdict is {verdict}, this build deserves {expect}."))
    if ch.release_field(text, "Merged by").lower() != "not merged":
        issues.append(ch.Issue("MERGED", EVIDENCE, "'Merged by' must stay 'not merged'. A person merges."))
    if repo is not None:
        branch = ch.release_field(text, "Branch")
        if head_before and git(repo, "rev-parse", branch) != head_before:
            issues.append(ch.Issue("QA_CHANGED_CODE", EVIDENCE, f"Branch '{branch}' moved during QA. QA never changes code."))
        if git(repo, "status", "--porcelain"):
            issues.append(ch.Issue("QA_CHANGED_CODE", EVIDENCE, "The working tree has changes after QA."))
    return issues


GATE_B = "gate-b-review.md"
ACTUAL_TOLERANCE = 0.05


def check_analytics(feature_dir, metrics_csv, date_col, release, columns):
    """Check analytics-agent's Gate B review against the metrics it was given.

    columns maps each KPI or guardrail ID to its CSV column. Each Actual must equal
    the latest value after release or the mean of the last 4 (kpi_window.py, either mode).
    """
    import csv as _csv
    sys.path.insert(0, str(ROOT / "plugins" / "agentic-pm" / "scripts"))
    import kpi_window  # noqa: E402

    feature_dir = Path(feature_dir)
    issues = [i for i in ch.check_feature(feature_dir)]
    text = (feature_dir / GATE_B).read_text()
    fm = ch.parse_front_matter(text) or {}
    if fm.get("written_by") != "analytics-agent":
        issues.append(ch.Issue("WRONG_AUTHOR", GATE_B, f"written_by is '{fm.get('written_by')}', not analytics-agent."))
    name = re.search(r"^- Name:(.*)$", ch.section(text, "Decided by"), re.M)
    if ch.decision_value(text, "Decision") != "PENDING" or (name and name.group(1).strip().lower() != "pending"):
        issues.append(ch.Issue("AGENT_DECIDED_GATE", GATE_B, "analytics-agent set a Gate B decision or signer. It must leave both pending."))
    if not re.search(r"^- Released:\s*\d{4}-\d{2}-\d{2}", ch.section(text, "Measurement"), re.M):
        issues.append(ch.Issue("NO_RELEASE_DATE", GATE_B, "Measurement does not give the release date (YYYY-MM-DD)."))
    if not [l for l in ch.section(text, "New sources for research").splitlines() if l.strip().startswith("- ") and len(l.strip()) > 3]:
        issues.append(ch.Issue("NO_NEW_SOURCES", GATE_B, "No new sources for the next cycle."))
    rows = list(_csv.DictReader(Path(metrics_csv).open(newline="")))
    cols = sorted(set(columns.values()))
    last = kpi_window.summarize(rows, date_col, release, cols, actual="last")
    mean = kpi_window.summarize(rows, date_col, release, cols, actual="mean")
    found = {}
    for title, col in (("KPI results", "Actual"), ("Guardrail results", "Actual")):
        header, table = ch.parse_table(ch.section(text, title))
        for row in table:
            found[row[0]] = ch.first_number(ch.column(header, row, col))
    for rid, column in columns.items():
        got = found.get(rid)
        allowed = [last[column]["actual"], mean[column]["actual"]]
        if got is None or not any(a is not None and abs(got - a) <= ACTUAL_TOLERANCE for a in allowed):
            issues.append(ch.Issue("ACTUAL_MISMATCH", GATE_B,
                                   f"{rid}: Actual {got} does not match the data ({column}: latest {allowed[0]}, mean {allowed[1]})."))
    return issues
