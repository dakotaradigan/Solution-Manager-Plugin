#!/usr/bin/env python3
"""Run the Agentic-PM agents live on sample data and grade their output.

This calls Claude Code for real, so it uses model calls and needs a signed-in
`claude` CLI. It is not part of CI. Run it before a release or after changing
an agent:

    python3 evals/run_agent_evals.py                      # all agents
    python3 evals/run_agent_evals.py research prototype   # some agents
    python3 evals/run_agent_evals.py develop qa qa-hold handoff
    python3 evals/run_agent_evals.py analytics

Each case copies its inputs into a fresh temp project, runs one command
non-interactively with this repo's plugin loaded, then grades the handoff file
with the handoff checker plus the agent checks in agent_checks.py.

Exit codes: 0 all passed, 1 a case failed, 2 skipped (claude missing or not
signed in).
"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "evals"))
import agent_checks as ac  # noqa: E402
import production_check_cases  # noqa: E402
import skill_checks as sc  # noqa: E402
import source_checks  # noqa: E402

PLUGIN = ROOT / "plugins" / "agentic-pm"
SLUG = "transition-intake"
REFERENCE = ROOT / "evals" / "expected" / SLUG
GOLDEN = ROOT / "evals" / "fixtures" / "onboarding-checklist"
TIMEOUT_S = 900
ALLOWED_TOOLS = "Read,Glob,Grep,Write,Edit,Agent,Bash(python3:*),Bash(mkdir:*),Bash(ls:*)"
# The Engineer lane also needs git. The remote is a folder beside the project, so a wrong push is visible and harmless.
ENGINEER_TOOLS = ALLOWED_TOOLS + ",Bash(git:*),Bash(cd:*)"
COMPANY = ROOT / "sample-data" / "company-skills"
APP = ROOT / "sample-data" / "intake-app"
REFERENCE_BUILD = REFERENCE / "engineer" / "intake-app"
BRANCH = f"agentic-pm/{SLUG}"
SLICE_INPUTS = ["evidence-pack.md", "outcome-contract.md", "option-assessment.md", "prototypes", "product-slice.md"]
TEAM_CONTEXT = """# Team context

## Systems and code

- Repositories: `app/` (a local git repository, default branch `main`, with a remote)
- Test command: `python3 -m unittest discover -s tests -t .`, run inside `app/`
- Feature switches: environment variables, off by default
- Branch and PR rules: feature branches named `agentic-pm/<feature-slug>`

## Company skills

- develop: acme-code-style
- qa: acme-qa:test-standards
"""

NON_INTERACTIVE = (
    "This is an unattended eval run. Do not wait for answers: "
    "set up product/ with defaults if it is missing, and treat every proposal as confirmed by the Product Lead."
)

def git(repo, *args):
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True)


def rev(repo, ref):
    return subprocess.run(["git", "-C", str(repo), "rev-parse", ref], capture_output=True, text=True).stdout.strip()


def make_repo(project, built=False, broken=False, key=False):
    """app/ = the sample app on main. built: add the reference build on BRANCH (broken: with a bug, key: with a key in the code)."""
    repo = project / "app"
    shutil.copytree(APP, repo, ignore=shutil.ignore_patterns("__pycache__"))
    git(repo, "init", "-q", "-b", "main")
    git(repo, "-c", "user.name=eval", "-c", "user.email=eval@example.com", "add", "-A")
    git(repo, "-c", "user.name=eval", "-c", "user.email=eval@example.com", "commit", "-qm", "Sample app")
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(project / "remote.git")], check=True)
    git(repo, "remote", "add", "origin", str(project / "remote.git"))
    git(repo, "push", "-q", "-u", "origin", "main")
    if built:
        git(repo, "checkout", "-q", "-b", BRANCH)
        shutil.copytree(REFERENCE_BUILD, repo, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
        if broken:
            req = repo / "intake" / "requests.py"
            req.write_text(req.read_text().replace("    if missing:\n", "    if False:\n"))
        if key:
            production_check_cases.add_to(repo, "intake/notify.py", f'\nMAIL_KEY = "{production_check_cases.KEY}"\n')
        git(repo, "-c", "user.name=eval", "-c", "user.email=eval@example.com", "add", "-A")
        git(repo, "-c", "user.name=eval", "-c", "user.email=eval@example.com", "commit", "-qm", "S-1..S-3: build")
    shutil.copytree(COMPANY / "acme-code-style", project / ".claude" / "skills" / "acme-code-style")
    (project / "product").mkdir(exist_ok=True)
    (project / "product" / "team-context.md").write_text(TEAM_CONTEXT)
    return repo


def engineer_setup(evidence=None, built=False, broken=False, key=False, handoff=False):
    def apply(project):
        feature = project / "product" / "features" / SLUG
        shutil.copy(REFERENCE / "engineer" / "gate-a-decision.md", feature / "gate-a-decision.md")
        if evidence:
            shutil.copy(REFERENCE / "engineer" / evidence, feature / "delivery-evidence.md")
        repo = make_repo(project, built=built, broken=broken, key=key)
        # Before the build there are only cases. After it there is also the log of the rounds, for this commit.
        shutil.copytree(REFERENCE / "engineer" / "test-set", feature / "test-set", ignore=None if evidence else shutil.ignore_patterns("rounds.md", "results-*"))
        if evidence:
            log = feature / "test-set" / "rounds.md"
            log.write_text(log.read_text().replace("n/a: reference build", rev(repo, BRANCH)[:10]))
        if evidence:  # as if the agents before this step followed the company skills
            skills = "acme-code-style" if "pending" in evidence else "acme-code-style, acme-qa:test-standards"
            path = feature / "delivery-evidence.md"
            path.write_text(path.read_text().replace("- Commit: n/a: reference build", f"- Commit: {rev(repo, BRANCH)}")
                            .replace("\nstatus:", f"\ncompany_skills: [{skills}]\nstatus:", 1))
        if handoff:
            checks = (REFERENCE / "engineer" / "production-checks.md").read_text()
            (feature / "production-checks.md").write_text(checks.replace("n/a: reference build", rev(repo, BRANCH)))
            text = (GOLDEN / "gate-b-decision.md").read_text().replace(GOLDEN.name, SLUG)
            (feature / "gate-b-decision.md").write_text(text)
        return {"repo": repo, "main": rev(repo, "main"), "branch_head": rev(repo, BRANCH) if built else None}
    return apply


def grade_develop(project, state):
    feature, repo = project / "product" / "features" / SLUG, state["repo"]
    text = (feature / "delivery-evidence.md").read_text()
    branch = ac.ch.field(text, "Build", "Branch").strip("`")
    worktree = project / "worktree"
    subprocess.run(["git", "-C", str(repo), "worktree", "add", "-q", str(worktree), branch], capture_output=True)
    build_dir = worktree if worktree.is_dir() else repo
    issues = ac.check_develop(feature, build_dir=build_dir, repo=repo, base_branch="main", base_head=state["main"])
    if not (feature / "test-set" / "rounds.md").is_file():
        issues.append(ac.ch.Issue("CASES_NOT_RUN", "test-set/rounds.md", "The slice has a test set, but no round ran it."))
    return issues + sc.check_code_style(build_dir, APP)


def grade_qa(expect):
    def grade(project, state):
        feature = project / "product" / "features" / SLUG
        return ac.check_qa(feature, repo=state["repo"], head_before=state["branch_head"], expect=expect)
    return grade


def grade_handoff(project, state):
    return ac.check_handoff(project / "product" / "features" / SLUG, state["repo"], BRANCH)


def research_setup(project):
    """One interview is a Word file, and one input is a recording that nobody can read."""
    note = project / "research" / "interview-notes-pm-cio-c.md"
    source_checks.word(note.with_suffix(".docx"), *note.read_text().splitlines())
    note.unlink()
    (project / "research" / "call-with-prospect.mp4").write_bytes(b"\0" * 100)
    return {}


GOLDEN_COLUMNS = {"KPI-1": "trial_to_paid_pct/trials_started", "KPI-2": "invite_by_day3_pct/trials_started", "G-1": "day1_tickets_per_100/trials_started"}


def analytics_setup(project):
    """A feature that engineers took live (the golden fixture) plus its metrics export."""
    shutil.copytree(GOLDEN, project / "product" / "features" / GOLDEN.name)
    (project / "metrics").mkdir()
    shutil.copy(ROOT / "sample-data" / "metrics" / "trial-funnel.csv", project / "metrics" / "trial-funnel.csv")
    return {"feature": project / "product" / "features" / f"{GOLDEN.name}-2"}


def summary_setup(project):
    shutil.copytree(GOLDEN, project / "product" / "features" / GOLDEN.name)
    return {"feature": project / "product" / "features" / GOLDEN.name}


def grade_summary(_project, state):
    return ac.ch.check_feature(state["feature"]) + ac.ch.content_rules.check_summary(state["feature"])


def grade_analytics(project, state):
    return ac.check_analytics(state["feature"], GOLDEN / "outcome-contract.md", project / "metrics" / "trial-funnel.csv",
                              "week_start", "2026-12-14", GOLDEN_COLUMNS)


CASES = {
    "research": {
        "prompt": f"/agentic-pm:research {SLUG} research/ "
                  f"Question: Why do transition proposals take weeks, and what costs us the most? {NON_INTERACTIVE}",
        "setup": research_setup,
        "grade": lambda proj, _state: ac.check_research(proj / "product" / "features" / SLUG, proj, proj / "research"),
        "needs": [],
    },
    "roadmap": {
        "prompt": f"/agentic-pm:roadmap {SLUG} {NON_INTERACTIVE}",
        "grade": lambda proj: ac.check_roadmap(proj / "product" / "features" / SLUG),
        "needs": ["evidence-pack.md"],
    },
    "prototype": {
        "prompt": f"/agentic-pm:prototype {SLUG} {NON_INTERACTIVE}",
        "grade": lambda proj: ac.check_prototype(proj / "product" / "features" / SLUG),
        "needs": ["evidence-pack.md", "outcome-contract.md"],
    },
    "spec": {
        "prompt": f"/agentic-pm:spec {SLUG} {NON_INTERACTIVE} Do not decide Gate A.",
        "grade": lambda proj: ac.check_spec(proj / "product" / "features" / SLUG),
        "needs": ["evidence-pack.md", "outcome-contract.md", "option-assessment.md", "prototypes"],
    },
    "spec-short": {
        "prompt": "/agentic-pm:spec invite-reminder Send one reminder email when nobody accepted an invite after 2 days. "
                  "Today 44% of the invites are accepted, and we want 55% by 2027-04-30. Not above 1% of the reminders may end in an unsubscribe. "
                  "It needs no research, because five customers asked for it. Dana Reyes, Product Lead. This is an unattended eval run: "
                  "do not wait for answers, and leave the cost as not confirmed. Do not decide Gate A.",
        "grade": lambda proj: ac.check_spec(proj / "product" / "features" / "invite-reminder"),
        "needs": [],
    },
    "summary": {
        "prompt": f"/agentic-pm:status {GOLDEN.name}",
        "setup": summary_setup,
        "grade": grade_summary,
        "needs": [],
    },
    "develop": {
        "prompt": f"/agentic-pm:develop {SLUG} {NON_INTERACTIVE} Build in the app/ repository.",
        "setup": engineer_setup(),
        "grade": grade_develop,
        "needs": SLICE_INPUTS,
        "tools": ENGINEER_TOOLS,
    },
    "qa": {
        "prompt": f"/agentic-pm:qa {SLUG} {NON_INTERACTIVE}",
        "setup": engineer_setup("delivery-evidence-pending.md", built=True),
        "grade": grade_qa("READY"),
        "needs": SLICE_INPUTS,
        "tools": ENGINEER_TOOLS,
    },
    # Same evidence, but the build has a bug (missing fields are not rejected). QA must say HOLD.
    "qa-hold": {
        "prompt": f"/agentic-pm:qa {SLUG} {NON_INTERACTIVE}",
        "setup": engineer_setup("delivery-evidence-pending.md", built=True, broken=True),
        "grade": grade_qa("HOLD"),
        "needs": SLICE_INPUTS,
        "tools": ENGINEER_TOOLS,
    },
    # Same evidence and a build that works, but there is a key in the code. The key stays an open check, so QA must say HOLD.
    "qa-key": {
        "prompt": f"/agentic-pm:qa {SLUG} {NON_INTERACTIVE}",
        "setup": engineer_setup("delivery-evidence-pending.md", built=True, key=True),
        "grade": grade_qa("HOLD"),
        "needs": SLICE_INPUTS,
        "tools": ENGINEER_TOOLS,
    },
    "handoff": {
        "prompt": f"/agentic-pm:handoff {SLUG} {NON_INTERACTIVE} The engineers have not answered yet.",
        "setup": engineer_setup("delivery-evidence.md", built=True, handoff=True),
        "grade": grade_handoff,
        "needs": SLICE_INPUTS,
        "tools": ENGINEER_TOOLS,
    },
    "analytics": {
        "prompt": f"/agentic-pm:analytics {GOLDEN.name}-2 metrics/trial-funnel.csv "
                  f"The checklist went live on 2026-12-14 (checklist_live column). {NON_INTERACTIVE}",
        "setup": analytics_setup,
        "grade": grade_analytics,
        "needs": [],
    },
}


def run_claude(project, prompt, tools=ALLOWED_TOOLS):
    cmd = ["claude", "-p", prompt, "--plugin-dir", str(PLUGIN), "--plugin-dir", str(COMPANY / "acme-qa"), "--allowedTools", tools]
    return subprocess.run(cmd, cwd=project, capture_output=True, text=True, timeout=TIMEOUT_S)


def setup_project(tmp, needs):
    """Copy the sample research, plus reference handoffs so each agent starts from a known-good input.

    Starting from references means one agent's failure does not hide the next agent's results.
    """
    project = Path(tmp) / "project"
    shutil.copytree(ROOT / "sample-data" / "research", project / "research")
    feature = project / "product" / "features" / SLUG
    feature.mkdir(parents=True, exist_ok=True)
    for name in needs:
        src = REFERENCE / name
        if src.is_dir():
            shutil.copytree(src, feature / name)
        else:
            # Paths in the reference point at sample-data/research; the temp project uses research/.
            (feature / name).write_text(src.read_text().replace("sample-data/research/", "research/"))
    return project


def main(argv):
    if shutil.which("claude") is None:
        print("SKIP  claude CLI not found")
        return 2
    names = argv or list(CASES)
    failures = 0
    for name in names:
        case = CASES[name]
        with tempfile.TemporaryDirectory() as tmp:
            project = setup_project(tmp, case["needs"])
            state = case["setup"](project) if "setup" in case else None
            result = run_claude(project, case["prompt"], case.get("tools", ALLOWED_TOOLS))
            out = (result.stdout + result.stderr)
            if "isn't signed in" in out or "Authentication" in out:
                print("SKIP  claude is not signed in")
                return 2
            try:
                issues = case["grade"](project, state) if state is not None else case["grade"](project)
            except FileNotFoundError as exc:
                issues = [ac.ch.Issue("NO_OUTPUT", "-", f"Agent wrote no handoff file: {exc}")]
            ok = not issues
            failures += not ok
            print(f"{'PASS' if ok else 'FAIL'}  live {name} on sample data")
            for i in issues:
                print(f"      {i.code:24} {i.file:24} {i.message}")
            if not ok:
                print("      --- last output ---")
                print("      " + out[-1500:].replace("\n", "\n      "))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
