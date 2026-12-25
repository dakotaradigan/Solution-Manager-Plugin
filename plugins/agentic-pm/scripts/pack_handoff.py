#!/usr/bin/env python3
"""Pack a finished local branch for engineers. Changes nothing in the repository and never pushes.

    python3 pack_handoff.py product/features/<feature-slug> [REPOSITORY] [--base BRANCH] [--json]

It checks that Gate B said HAND-OFF and that the branch still is the commit that QA
verified. Then it writes handoff/<feature-slug>.bundle, one file that holds the branch
for another computer, and prints the commits, the size, the score of the production checks, the company skills and
the commands for the engineer. It refuses a branch with a password or key in its code.
Exit code 1 means that the branch is not ready to hand over.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import check_handoffs as ch
import production_checks


class NotReady(Exception):
    pass


def git(repo, *args, ok=(0,)):
    out = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8")
    if out.returncode not in ok:
        raise NotReady(f"git {args[0]}: {out.stderr.strip() or out.stdout.strip()}")
    return out.stdout.strip()


def commit_of(repo, name):
    return git(repo, "rev-parse", "--verify", "--quiet", f"{name}^{{commit}}", ok=(0, 1))


def find_base(repo, wanted):
    """The branch that engineers merge into: the one named, else the remote's default, else main or master."""
    remote_default = git(repo, "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD", ok=(0, 1))
    names = [f"origin/{wanted}", wanted] if wanted else [remote_default, "origin/main", "origin/master", "main", "master"]
    for name in names:
        if name and commit_of(repo, name):
            return name
    raise NotReady(f"No base branch found. Tried {', '.join(n for n in names if n)}. Name it with --base.")


def uncommitted(repo, feature):
    """The changes that no commit has. product/ can be in the same repository, but its files are notes and not the build."""
    notes = os.path.relpath(Path(feature).resolve().parent.parent, git(repo, "rev-parse", "--show-toplevel"))
    others = [] if notes.startswith("..") else [f":(top,exclude){notes}"]
    return git(repo, "status", "--porcelain", "--", ":/", *others)


def pack(feature, repo, base=None):
    feature = Path(feature)
    slug = feature.name
    state = ch.feature_stage(feature)
    if state["last_file"] != "gate-b-decision" or state["decision"] != "HAND-OFF":
        raise NotReady(f"Gate B has not said HAND-OFF, or the handoff exists. Next: {state['next_step']}")
    evidence = ch.read(feature / "delivery-evidence.md")
    skills = ch.company_skills(evidence)
    checks = feature / production_checks.FILE
    score = [ch.field(ch.read(checks), "Build", "Score")] if checks.is_file() else []
    score += [f"open: {row['ID']} {row['What must be true']}: {row['Proof or reason']} ({row['Owner']})" for row in production_checks.open_checks(ch.read(checks))] if score else []
    if (feature / "test-set").is_dir():
        shutil.copytree(feature / "test-set", feature / "handoff" / "test-set", dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("review.html", "new.csv", "marks.csv", "promptfooconfig.json"))
    branch, commit = (ch.field(evidence, "Build", label).strip("`") for label in ("Branch", "Commit"))
    if branch.lower().startswith("n/a"):
        return {"repository": branch, "branch": branch, "commit": commit, "base": "n/a: no repository", "bundle": "n/a: no repository",
                "take": f"Take the files in {feature / 'build'}", "commits": [], "size": "", "checks": score, "skills": skills, "warnings": []}
    if repo is None:
        raise NotReady("The build is on a branch. Name its repository.")

    head = commit_of(repo, f"refs/heads/{branch}")
    if not head:
        raise NotReady(f"There is no local branch '{branch}' in {repo}.")
    if len(commit) < 7 or not head.startswith(commit):
        raise NotReady(f"'{branch}' is at {head[:10]}, but QA verified {commit}. Run /agentic-pm:qa {slug} to check it again.")
    base = find_base(repo, base)
    start = git(repo, "merge-base", base, branch)
    commits = git(repo, "log", "--reverse", "--format=%h %s", f"{start}..{branch}").splitlines()
    if not commits:
        raise NotReady(f"'{branch}' has no commits that {base} does not have.")
    secrets = production_checks.find_secrets(production_checks.new_code(repo, commit, base.removeprefix("origin/"))[1])
    if secrets:  # the last moment to stop it: after a push it is public
        raise NotReady(f"There is a {secrets[0]}. Remove it from the branch and its history, change the key, and run /agentic-pm:qa {slug} again.")

    warnings = []
    if git(repo, "branch", "--show-current") == branch and uncommitted(repo, feature):
        warnings.append("Some changes on the branch are not committed. Engineers will not get them.")
    moved = int(git(repo, "rev-list", "--count", f"{start}..{base}"))
    if moved:
        warnings.append(f"{base} has {moved} newer commits. Engineers must update the branch.")
    if not base.startswith("origin/"):
        warnings.append(f"{base} is a local branch. The bundle works only where commit {start[:10]} exists.")

    bundle = feature / "handoff" / f"{slug}.bundle"
    bundle.parent.mkdir(exist_ok=True)
    git(repo, "bundle", "create", str(bundle.resolve()), f"{start}..refs/heads/{branch}")
    target = base.removeprefix("origin/")
    pr_text = os.path.relpath(feature.resolve() / ch.PR_TEXT, Path(repo).resolve())
    return {
        "repository": git(repo, "remote", "get-url", "origin", ok=(0, 2)) or str(Path(repo).resolve()),
        "branch": branch, "commit": commit, "base": f"{target} at {start[:10]}", "bundle": f"handoff/{bundle.name}",
        "take": f"git fetch {bundle.name} {branch}:{branch}",
        "push": f"git push -u origin {branch}",
        "open": f'gh pr create --base {target} --head {branch} --title "<title>" --body-file {pr_text}',
        "commits": commits, "size": git(repo, "diff", "--shortstat", start, branch), "checks": score, "skills": skills, "warnings": warnings,
    }


def main(argv):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("feature")
    p.add_argument("repository", nargs="?")
    p.add_argument("--base", help="The branch that engineers merge into. Default: the remote's default branch")
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    try:
        result = pack(a.feature, a.repository, a.base)
    except NotReady as why:
        print(f"Not ready: {why}", file=sys.stderr)
        return 1
    if a.json:
        print(json.dumps(result, indent=2))
        return 0
    for key, value in result.items():
        for line in value if isinstance(value, list) else [value]:
            print(f"{key:<11} {line}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
