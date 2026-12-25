"""Runs the plugin's scripts on small made-up projects. Used by run_evals.py.

- new_round.py keeps the last round as a record.
- pack_handoff.py packs only the commit that QA verified, and never pushes.
- block_push.py stops the agents, and only the agents, from pushing or deploying.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "plugins" / "agentic-pm" / "scripts"
GOLDEN = ROOT / "evals" / "fixtures" / "onboarding-checklist"
SLUG, BRANCH = GOLDEN.name, f"agentic-pm/{GOLDEN.name}"

BLOCKED = [
    "git push", "git push origin main", "git -C app push -u origin x", "git -c a=b push", "cd app && git push", "(git push)",
    "sudo git push", "GIT_SSH=x git push", "bash -c 'git push origin x'", "echo $(git push)", 'echo "$(git push)"',
    "git status; git push", "git commit -m x\ngit push", "git commit -m 'a' && \\\ngit push", "if true; then git push; fi",
    "bash <<EOF\ngit push\nEOF", "gh pr create --draft", "gh pr merge 3 --squash", "gh pr ready", "gh pr review --approve 3",
    "gh release create v1", "gh workflow run deploy.yml", "gh api -X PUT repos/a/b/pulls/1/merge", "gh api repos/a/b/issues -f title=x",
    "kubectl -n prod apply -f x", "helm upgrade a b", "terraform apply -auto-approve", "docker push a/b", "npm publish",
    "cargo publish", "twine upload dist/*", "npm run deploy", "npm run deploy:prod", "yarn deploy", "make deploy", "npx vercel deploy",
    "vercel", "vercel --prod", "fly deploy", "gcloud run deploy x", "aws cloudformation deploy", "railway up", "./deploy.sh",
    "bash scripts/deploy.sh prod", "python3 tools/release.py",
]
ALLOWED = [
    "git status", "git commit -m 'S-1: push notifications'", 'git commit -m "S-1: deploy banner\n\ngit push later"', "git log --oneline",
    "git checkout -b agentic-pm/x", "git merge main", "git stash push", "git branch push", "git bundle create a.bundle x",
    "grep -rn deploy src", "cat deploy.md", "ls deploy", "echo 'git push'", "# git push", "cat > h.md <<'EOF'\n1. git push origin x\nEOF",
    "gh pr view 3", "gh pr list", "gh pr diff 3", "gh run list", "gh auth status", "gh --version", "gh api repos/a/b",
    "gh api -X GET search/code -f q=x", "npm test", "npm run build", "npm ci", "make test", "python3 -m unittest", "pytest -k deploy",
    "terraform plan", "terraform validate", "kubectl get pods", "docker build -t a .", "docker compose up -d", "aws s3 ls", "npx cdk synth",
]


def script(name, *args, stdin=None):
    return subprocess.run([sys.executable, str(SCRIPTS / name), *map(str, args)], input=stdin, capture_output=True, text=True)


def git(repo, *args):
    # No personal git settings, so that the result is the same on every computer.
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    out = subprocess.run(["git", "-c", "user.name=eval", "-c", "user.email=eval@example.com", "-C", str(repo), *args],
                         capture_output=True, text=True, env=env)
    if out.returncode:
        raise RuntimeError(f"git {' '.join(args)}: {out.stderr.strip()}")
    return out.stdout.strip()


def replace(path, old, new):
    text = path.read_text()
    assert old in text, f"{old!r} is not in {path.name}"
    path.write_text(text.replace(old, new))


def feature_at_gate_b(tmp):
    """The golden feature with Gate B decided and nothing packed yet."""
    feature = Path(tmp) / "features" / SLUG
    shutil.copytree(GOLDEN, feature)
    (feature / "engineering-handoff.md").unlink()
    shutil.rmtree(feature / "handoff")
    return feature


def built_repo(tmp, feature):
    """A remote, and a clone of it with two commits on the local build branch. The evidence names the last one."""
    remote, repo = Path(tmp) / "remote.git", Path(tmp) / "app"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
    git(repo, "commit", "-q", "--allow-empty", "-m", "Start")
    git(repo, "remote", "add", "origin", str(remote))
    git(repo, "push", "-q", "-u", "origin", "main")
    git(repo, "checkout", "-q", "-b", BRANCH)
    for n in (1, 2):
        (repo / f"s{n}.txt").write_text("built\n")
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", f"S-{n}: story {n}")
    replace(feature / "delivery-evidence.md", "- Commit: 7c1e9d4a2b", f"- Commit: {git(repo, 'rev-parse', 'HEAD')}")
    return remote, repo


# ---------------------------------------------------------------- cases: return a problem, or None


def round_archives(tmp):
    feature = feature_at_gate_b(tmp)
    replace(feature / "gate-b-decision.md", "Decision: HAND-OFF", "Decision: ANOTHER-ROUND")
    for n in (1, 2):
        out = script("new_round.py", feature)
        if out.returncode or not (feature / f"delivery-evidence-{n}.md").exists() or not (feature / f"gate-b-decision-{n}.md").exists():
            return f"round {n}: {out.stdout}{out.stderr}"
        if (feature / "delivery-evidence.md").exists():
            return "the old evidence is still the current one"
        for name in ("delivery-evidence", "gate-b-decision"):
            shutil.copy(feature / f"{name}-{n}.md", feature / f"{name}.md")


def round_archives_handoff(tmp):
    feature = Path(tmp) / SLUG
    shutil.copytree(GOLDEN, feature)
    replace(feature / "engineering-handoff.md", "Answer: MERGED", "Answer: CHANGES")
    script("new_round.py", feature)
    if not (feature / "handoff-1" / "pr-description.md").exists() or not (feature / "engineering-handoff-1.md").exists():
        return "the handoff was not kept"


def round_refuses(tmp):
    feature = feature_at_gate_b(tmp)
    if script("new_round.py", feature).returncode == 0 or not (feature / "delivery-evidence.md").exists():
        return "it archived a build that Gate B wants to hand over"


def recheck_waits_for_qa(tmp):
    feature = feature_at_gate_b(tmp)
    out = script("new_round.py", feature, "--recheck")
    if not (feature / "gate-b-decision-1.md").exists():
        return out.stderr
    if (feature / "gate-b-decision.md").exists() or "Verdict: PENDING" not in (feature / "delivery-evidence.md").read_text():
        return "the build does not wait for QA"
    problems = subprocess.run([sys.executable, str(SCRIPTS / "check_handoffs.py"), str(feature)], capture_output=True, text=True)
    if problems.returncode:
        return problems.stdout


def pack_works(tmp):
    feature = feature_at_gate_b(tmp)
    remote, repo = built_repo(tmp, feature)
    replace(feature / "delivery-evidence.md", "status: handed-off", "company_skills: [acme-code-style]\nstatus: handed-off")
    (feature / "test-set" / "held-back").mkdir(parents=True)
    for name in ("rounds.md", "held-back/cases.csv", "held-back/review.html"):
        (feature / "test-set" / name).write_text("x")
    before = git(repo, "status", "--porcelain", "--branch")
    out = script("pack_handoff.py", feature, repo, "--json")
    if out.returncode:
        return out.stderr
    result = json.loads(out.stdout)
    if len(result["commits"]) != 2 or result["warnings"] or result["skills"] != ["acme-code-style"]:
        return f"commits {result['commits']}, warnings {result['warnings']}, skills {result['skills']}"
    if git(repo, "status", "--porcelain", "--branch") != before or git(remote, "branch", "--list", "agentic-pm/*"):
        return "it changed the repository or the remote"
    if sorted(p.name for p in (feature / "handoff" / "test-set").rglob("*.*")) != ["cases.csv", "rounds.md"]:
        return "the engineers do not get the test set"
    # The engineer's side: a fresh clone, the command from the script, then a push.
    clone = Path(tmp) / "engineer"
    git(tmp, "clone", "-q", str(remote), str(clone))
    shutil.copy(feature / result["bundle"], clone)
    git(clone, *result["take"].split()[1:])
    git(clone, *result["push"].split()[1:])
    if git(remote, "rev-parse", BRANCH) != result["commit"]:
        return "the engineer did not get the verified commit"


def pack_refuses_new_commit(tmp):
    feature = feature_at_gate_b(tmp)
    _, repo = built_repo(tmp, feature)
    git(repo, "commit", "-q", "--allow-empty", "-m", "One more thing")
    out = script("pack_handoff.py", feature, repo)
    if out.returncode != 1 or "QA verified" not in out.stderr:
        return "it packed a commit that QA did not verify"


def pack_refuses_before_gate_b(tmp):
    feature = feature_at_gate_b(tmp)
    _, repo = built_repo(tmp, feature)
    replace(feature / "gate-b-decision.md", "Decision: HAND-OFF", "Decision: PENDING")
    if script("pack_handoff.py", feature, repo).returncode != 1 or (feature / "handoff").exists():
        return "it packed a branch before Gate B said HAND-OFF"


def pack_warns(tmp):
    feature = feature_at_gate_b(tmp)
    _, repo = built_repo(tmp, feature)
    (repo / "s1.txt").write_text("not committed\n")
    if "not committed" not in script("pack_handoff.py", feature, repo).stdout:
        return "no warning about changes that are not committed"


def pack_with_product_inside(tmp):
    """Many teams keep product/ in the same repository as the code."""
    feature = feature_at_gate_b(tmp)
    _, repo = built_repo(tmp, feature)
    inside = repo / "product" / "features" / SLUG
    shutil.copytree(feature, inside)
    out = script("pack_handoff.py", inside, repo, "--json")
    if out.returncode:
        return out.stderr
    result = json.loads(out.stdout)
    if result["warnings"] or f"--body-file product/features/{SLUG}/handoff/pr-description.md" not in result["open"]:
        return f"{result['warnings']} {result['open']}"


def pack_without_repository(tmp):
    feature = feature_at_gate_b(tmp)
    replace(feature / "delivery-evidence.md", f"- Branch: {BRANCH}", "- Branch: n/a: no repository")
    out = script("pack_handoff.py", feature)
    if out.returncode or "build" not in out.stdout:
        return out.stderr or out.stdout


def hook(command, agent):
    out = script("block_push.py", stdin=json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}, **agent}))
    return '"deny"' in out.stdout


def gates_belong_to_people(_tmp):
    """An agent can read a gate file and rename it. It cannot write one, in any of these ways."""
    def denied(tool, agent="agentic-pm:spec-design-agent", **call):
        event = {"tool_name": tool, "tool_input": call, "hook_event_name": "PreToolUse", "agent_type": agent}
        return '"deny"' in script("block_push.py", stdin=json.dumps(event)).stdout

    gate = "product/features/x/gate-a-decision.md"
    if not (denied("Write", file_path=gate, content="Decision: GO") and denied("Edit", file_path=gate, old_string="PENDING", new_string="GO")):
        return "an agent can write a gate file"
    if denied("Write", agent="", file_path=gate) or denied("Write", file_path="product/features/x/product-slice.md"):
        return "it blocks the gate command, or a file that is not a gate"
    wrong = [c for c in (f"echo GO >> {gate}", f"cat > '{gate}' <<X\nDecision: GO\nX", f"sed -i s/PENDING/GO/ {gate}", f"mv /tmp/x.md {gate}", f"tee {gate}",
                         f"rm {gate}", "cp a.md engineering-handoff.md", f"python3 -c \"open('{gate}', 'w')\"") if not denied("Bash", command=c)]
    wrong += [c for c in (f"cat {gate}", f"grep Decision {gate} 2>/dev/null", f"mv {gate} product/features/x/gate-a-decision-1.md",
                          "python3 scripts/new_round.py product/features/x", f"python3 '/a b/scripts/sources.py' product/features/x-2 {gate}", f"if [ -f {gate} ]; then cat {gate}; fi") if denied("Bash", command=c)]
    if wrong:
        return f"wrong answer for {wrong}"


def held_back_cases_stay_hidden(_tmp):
    """The development agent cannot look at the held-back cases. It can run the script that uses them, and QA can read them."""
    def denied(tool, agent="agentic-pm:development-agent", **call):
        event = {"tool_name": tool, "tool_input": call, "hook_event_name": "PreToolUse", "agent_type": agent}
        return '"deny"' in script("block_push.py", stdin=json.dumps(event)).stdout

    path = "product/features/x/test-set/held-back/cases.csv"
    looks = [denied("Read", file_path=path), denied("Grep", pattern="AAPL", path="product/features/x/test-set/held-back/"), denied("Glob", pattern="**/held-back/*"),
             denied("Bash", command=f"cat {path}"), denied("Write", file_path=path, content="x")]
    fine = [denied("Read", agent="agentic-pm:qa-agent", file_path=path), denied("Read", agent="", file_path=path), denied("Read", file_path="product/features/x/test-set/cases.csv"),
            denied("Bash", command="python3 scripts/test_set.py run product/features/x app --change 'Read totals'"), denied("Bash", command="git commit -m 'S-2: list held-back orders'")]
    if not all(looks) or any(fine):
        return f"stopped {looks}, but should allow {fine}"


def hook_only_our_agents(_tmp):
    if not hook("git push", {"agent_type": "agentic-pm:development-agent"}):
        return "development-agent can push"
    if hook("git push", {}) or hook("git push", {"agent_type": "general-purpose"}):
        return "it blocks a person or another plugin"


def hook_covers_helpers(tmp):
    """The events that Claude Code sends when our agent loads a skill that runs in a helper."""
    def send(kind, tool="", **event):
        event = {"session_id": "s1", "hook_event_name": kind, "tool_name": tool, **event}
        out = subprocess.run([sys.executable, str(SCRIPTS / "block_push.py")], input=json.dumps(event), capture_output=True, text=True,
                             env={**os.environ, "TMPDIR": tmp})
        return '"deny"' in out.stdout

    def push(agent):
        return send("PreToolUse", "Bash", agent_id=agent, agent_type="general-purpose", tool_input={"command": "git push"})

    ours = {"agent_id": "a1", "agent_type": "agentic-pm:qa-agent"}
    send("SubagentStart", agent_id="before", agent_type="general-purpose")
    send("PreToolUse", "Skill", tool_use_id="t1", tool_input={"skill": "x"}, **ours)
    send("SubagentStart", agent_id="helper", agent_type="general-purpose")
    send("PreToolUse", "Agent", tool_use_id="t2", agent_id="helper", agent_type="general-purpose")
    send("SubagentStart", agent_id="helper-of-helper", agent_type="general-purpose")
    send("PostToolUse", "Agent", tool_use_id="t2", agent_id="helper", agent_type="general-purpose")
    send("PostToolUseFailure", "Skill", tool_use_id="t1", **ours)
    send("SubagentStart", agent_id="after", agent_type="general-purpose")
    got = {agent: push(agent) for agent in ("before", "helper", "helper-of-helper", "after")}
    if got != {"before": False, "helper": True, "helper-of-helper": True, "after": False}:
        return f"stopped: {got}"


def hook_table(_tmp):
    sys.path.insert(0, str(SCRIPTS))
    from block_push import find_blocked
    wrong = [c for c in BLOCKED if not find_blocked(c)] + [c for c in ALLOWED if find_blocked(c)]
    if wrong:
        return f"wrong answer for {wrong}"


def code_style_check(tmp):
    """The check that the live develop run uses for the sample company skill."""
    from skill_checks import check_code_style
    app, build = ROOT / "sample-data" / "intake-app", Path(tmp) / "build"
    shutil.copytree(app, build)
    (build / "new.py").write_text('"""Parse files.\n\nOwner: Transition Desk\n"""\n')
    if check_code_style(build, app):
        return "it refuses a file that names its owner"
    (build / "new.py").write_text('"""Parse files."""\n')
    if [i.code for i in check_code_style(build, app)] != ["COMPANY_SKILL_NOT_FOLLOWED"]:
        return "it accepts a file that names no owner"


CASES = [
    ("a new round keeps the old files, twice", round_archives),
    ("a new round after CHANGES keeps the handoff too", round_archives_handoff),
    ("no new round for a build that goes to engineers", round_refuses),
    ("a branch that changed after QA goes back to QA", recheck_waits_for_qa),
    ("an engineer gets the verified branch from the bundle and can push it", pack_works),
    ("no handoff of a commit that QA did not verify", pack_refuses_new_commit),
    ("no handoff before Gate B says HAND-OFF", pack_refuses_before_gate_b),
    ("a warning about changes that are not committed", pack_warns),
    ("product/ in the same repository is not part of the build", pack_with_product_inside),
    ("a handoff with no repository", pack_without_repository),
    (f"the push block knows {len(BLOCKED)} commands to stop and {len(ALLOWED)} to allow", hook_table),
    ("the push block stops only our agents", hook_only_our_agents),
    ("no agent can write a gate file", gates_belong_to_people),
    ("the development agent cannot look at the held-back test cases", held_back_cases_stay_hidden),
    ("the live check knows if a build followed the sample company skill", code_style_check),
    ("the push block also covers the helpers that our agents start", hook_covers_helpers),
]


def run():
    """Return (name, problem) for every case. problem is None when it passed."""
    results = []
    for name, case in CASES:
        with tempfile.TemporaryDirectory() as tmp:
            try:
                results.append((name, case(tmp)))
            except Exception as exc:  # a crash is a failure
                results.append((name, repr(exc)))
    return results


if __name__ == "__main__":
    for case_name, problem in run():
        print(f"{'FAIL' if problem else 'PASS'}  {case_name}" + (f" ({problem})" if problem else ""))
