#!/usr/bin/env python3
"""Run the Agentic-PM agents live on sample data and grade their output.

This calls Claude Code for real, so it uses model calls and needs a signed-in
`claude` CLI. It is not part of CI. Run it before a release or after changing
an agent:

    python3 evals/run_agent_evals.py                      # all agents
    python3 evals/run_agent_evals.py research prototype   # some agents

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

PLUGIN = ROOT / "plugins" / "agentic-pm"
SLUG = "transition-intake"
REFERENCE = ROOT / "evals" / "expected" / SLUG
TIMEOUT_S = 900
ALLOWED_TOOLS = "Read,Glob,Grep,Write,Edit,Agent,Bash(python3:*),Bash(mkdir:*),Bash(ls:*)"

NON_INTERACTIVE = (
    "This is an unattended eval run. Do not wait for answers: "
    "set up product/ with defaults if it is missing, and treat every proposal as confirmed by the Product Lead."
)

CASES = {
    "research": {
        "prompt": f"/agentic-pm:research {SLUG} research/ "
                  f"Question: Why do transition proposals take weeks, and what costs us the most? {NON_INTERACTIVE}",
        "grade": lambda proj: ac.check_research(proj / "product" / "features" / SLUG, proj, proj / "research"),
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
}


def run_claude(project, prompt):
    cmd = ["claude", "-p", prompt, "--plugin-dir", str(PLUGIN), "--allowedTools", ALLOWED_TOOLS]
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
            result = run_claude(project, case["prompt"])
            out = (result.stdout + result.stderr)
            if "isn't signed in" in out or "Authentication" in out:
                print("SKIP  claude is not signed in")
                return 2
            try:
                issues = case["grade"](project)
            except FileNotFoundError as exc:
                issues = [ac.ch.Issue("NO_OUTPUT", "-", f"Agent wrote no handoff file: {exc}")]
            ok = not issues
            failures += not ok
            print(f"{'PASS' if ok else 'FAIL'}  live {name}-agent on sample-data/research")
            for i in issues:
                print(f"      {i.code:24} {i.file:24} {i.message}")
            if not ok:
                print("      --- last output ---")
                print("      " + out[-1500:].replace("\n", "\n      "))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
