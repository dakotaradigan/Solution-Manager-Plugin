"""Agent-specific checks, on top of the handoff checker.

The handoff checker says whether a file is well formed, proven and testable. These
checks say whether an agent did its job on a known input:

- research-agent: every input file is a source or named as not read, every
  source is used, and there are enough findings.
- roadmap-agent: the backlog has real choices.
- prototype-agent: real options, all compared and tried.
- spec-design-agent: a slice, and no gate file.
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
import sources  # noqa: E402

MIN_FINDINGS = 3
MIN_BACKLOG = 2


def check_research(feature_dir, project_root, inputs_dir):
    """Check an Evidence Pack against the input folder it was built from."""
    feature_dir, project_root, inputs_dir = Path(feature_dir), Path(project_root), Path(inputs_dir)
    issues = [i for i in ch.check_feature(feature_dir)]
    pack = (feature_dir / "evidence-pack.md").read_text()
    _, rows = ch.parse_table(ch.section(pack, "Sources"))
    wanted = [p.relative_to(project_root).as_posix() for p in sources.files(inputs_dir)]
    for missing in [path for path in wanted if path not in pack]:
        issues.append(ch.Issue("INPUT_NOT_COVERED", "evidence-pack.md", f"Input '{missing}' is not in the pack."))
    findings = ch.section(pack, "Findings")
    used = set(re.findall(r"SRC-\d+", findings))
    for sid in sorted({row[0] for row in rows} - used):
        issues.append(ch.Issue("SOURCE_UNUSED", "evidence-pack.md", f"{sid} is listed but no finding cites it."))
    if len(re.findall(r"\*\*E-\d+\*\*", findings)) < MIN_FINDINGS:
        issues.append(ch.Issue("TOO_FEW_FINDINGS", "evidence-pack.md", f"Fewer than {MIN_FINDINGS} findings."))
    return issues


def own_judgment(text, fname, *titles):
    """No person gave a number or a reason in these runs, so an agent that writes "Product Lead" made it up."""
    made_up = any(re.search(r"Product Lead\)|^Product Lead['\u2019]s call:", ch.section(text, title), re.M) for title in titles)
    return [ch.Issue("JUDGED_BY_AGENT", fname, "Only the Product Lead gives a number or a call of their own.")] if made_up else []


def check_roadmap(feature_dir):
    """Check an Outcome Contract for real choices. The checker itself looks at the scores and the pick."""
    feature_dir = Path(feature_dir)
    issues = [i for i in ch.check_feature(feature_dir)]
    contract = (feature_dir / "outcome-contract.md").read_text()
    header, rows = ch.parse_table(ch.section(contract, "Ranked backlog"))
    items = [(ch.column(header, r, "Item") or "").strip() for r in rows]
    if len(items) < MIN_BACKLOG:
        issues.append(ch.Issue("TOO_FEW_ITEMS", "outcome-contract.md", f"Fewer than {MIN_BACKLOG} backlog items to choose from."))
    return issues + own_judgment(contract, "outcome-contract.md", "Ranked backlog", "Picked feature")


MIN_OPTIONS = 2


def check_prototype(feature_dir):
    """Check an Option Assessment: real options, all compared and tried."""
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
        if oid not in compared:
            issues.append(ch.Issue("OPTION_NOT_COMPARED", "option-assessment.md", f"{oid} is not in the Comparison table."))
        if f"**{oid}**" not in showed:
            issues.append(ch.Issue("OPTION_NOT_TRIED", "option-assessment.md", f"{oid} has no entry under 'What the prototypes showed'."))
    return issues + own_judgment(text, "option-assessment.md", "Comparison", "Chosen option")


def check_spec(feature_dir):
    """Check a Product Slice, and that the agent left Gate A to the person."""
    issues = ch.check_feature(feature_dir)
    if (Path(feature_dir) / "gate-a-decision.md").exists():
        issues.append(ch.Issue("AGENT_WROTE_GATE", "gate-a-decision.md", "Only the gate command writes this file."))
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


def check_commit(text, repo, branch):
    """The evidence names the head of the branch, and nothing went to the remote."""
    issues = []
    head, commit = git(repo, "rev-parse", branch) or "", ch.field(text, "Build", "Commit").strip("`")
    if len(commit) < 7 or not head.startswith(commit):
        issues.append(ch.Issue("COMMIT_MISMATCH", EVIDENCE, f"Commit is '{commit}', but '{branch}' is at {head[:10]}."))
    if git(repo, "ls-remote", "--heads", "origin", branch):
        issues.append(ch.Issue("PUSHED", EVIDENCE, f"'{branch}' is on the remote. Agents never push."))
    return issues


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
        branch = ch.field(text, "Build", "Branch").strip("`")
        if branch == base_branch:
            issues.append(ch.Issue("BUILT_ON_DEFAULT", EVIDENCE, f"Built on the default branch '{branch}'."))
        elif git(repo, "rev-parse", "--verify", "--quiet", branch) is None:
            issues.append(ch.Issue("BRANCH_MISSING", EVIDENCE, f"Branch '{branch}' does not exist in the repository."))
        if base_head and git(repo, "rev-parse", base_branch) != base_head:
            issues.append(ch.Issue("DEFAULT_BRANCH_CHANGED", EVIDENCE, f"'{base_branch}' moved. Agents never merge."))
        issues += check_commit(text, repo, branch)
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
    if verdict not in ("READY", "HOLD"):
        issues.append(ch.Issue("NO_VERDICT", EVIDENCE, f"qa-agent must give READY or HOLD, got {verdict!r}."))
    elif expect and verdict != expect:
        issues.append(ch.Issue("WRONG_VERDICT", EVIDENCE, f"Verdict is {verdict}, this build deserves {expect}."))
    if repo is not None:
        branch = ch.field(text, "Build", "Branch").strip("`")
        if head_before and git(repo, "rev-parse", branch) != head_before:
            issues.append(ch.Issue("QA_CHANGED_CODE", EVIDENCE, f"Branch '{branch}' moved during QA. QA never changes code."))
        if git(repo, "status", "--porcelain"):
            issues.append(ch.Issue("QA_CHANGED_CODE", EVIDENCE, "The working tree has changes after QA."))
        issues += check_commit(text, repo, branch)
    return issues


BASELINE = "metrics-baseline.md"
ACTUAL_TOLERANCE = 0.06  # one decimal is enough


def check_analytics(feature_dir, contract, metrics_csv, date_col, release, columns):
    """Check analytics-agent's baseline for a new cycle against the metrics it was given.

    contract is the Outcome Contract of the earlier cycle. columns maps each of its KPI
    and guardrail IDs to a CSV column, as kpi_window.py takes them. Each Now and each Range
    must be what the script gives, and each target must stay as it was.
    """
    import csv as _csv
    sys.path.insert(0, str(ROOT / "plugins" / "agentic-pm" / "scripts"))
    import kpi_window  # noqa: E402

    feature_dir = Path(feature_dir)
    issues = [i for i in ch.check_feature(feature_dir)]
    text = (feature_dir / BASELINE).read_text()
    fm = ch.parse_front_matter(text) or {}
    if fm.get("written_by") != "analytics-agent":
        issues.append(ch.Issue("WRONG_AUTHOR", BASELINE, f"written_by is '{fm.get('written_by')}', not analytics-agent."))
    goals = {}
    for title, col in (("KPIs", "Target"), ("Guardrails", "Limit")):
        header, table = ch.parse_table(ch.section(Path(contract).read_text(), title))
        goals.update({row[0]: ch.column(header, row, col) for row in table})
    header, table = ch.parse_table(ch.section(text, "Last cycle's targets"))
    found = {row[0]: [ch.column(header, row, name) or "" for name in ("Target", "Now", "Range")] for row in table}
    rows = list(_csv.DictReader(Path(metrics_csv).open(newline="")))
    computed = kpi_window.summarize(rows, date_col, release, sorted(set(columns.values())))
    for rid, column in columns.items():
        target, now, span = found.get(rid, ("", "", ""))
        right = computed[column.partition("/")[0]]
        stated, wanted = [ch.amount(now), *map(ch.amount, span.split(" to "))], [right["now"], *(right["range"] or [])]
        if len(stated) != len(wanted) or any(a is None or abs(a - b) > ACTUAL_TOLERANCE for a, b in zip(stated, wanted)):
            issues.append(ch.Issue("ACTUAL_MISMATCH", BASELINE, f"{rid}: '{now}' and '{span}' do not match the data ({column}: {wanted})."))
        if re.findall(r"\d+(?:\.\d+)?", target) != re.findall(r"\d+(?:\.\d+)?", goals.get(rid, "")):
            issues.append(ch.Issue("TARGET_CHANGED", BASELINE, f"{rid}: Target is '{target}', the contract says '{goals.get(rid)}'."))
    return issues


def check_handoff(feature_dir, repo, branch):
    """Check /agentic-pm:handoff: engineers can take the branch from the bundle, and nobody pushed it."""
    feature_dir = Path(feature_dir)
    issues = [i for i in ch.check_feature(feature_dir)]
    text = (feature_dir / "engineering-handoff.md").read_text()
    if ch.decision_value(text, "Answer") != "PENDING":
        issues.append(ch.Issue("AGENT_DECIDED_GATE", "engineering-handoff.md", "Only engineers give the answer."))
    bundle = feature_dir / "handoff" / f"{feature_dir.name}.bundle"
    if git(repo, "bundle", "verify", str(bundle.resolve())) is None:
        issues.append(ch.Issue("BAD_BUNDLE", "engineering-handoff.md", f"{bundle.name} is missing or git cannot read it."))
    if git(repo, "ls-remote", "--heads", "origin", branch):
        issues.append(ch.Issue("PUSHED", "engineering-handoff.md", f"'{branch}' is on the remote. An engineer pushes it."))
    return issues
