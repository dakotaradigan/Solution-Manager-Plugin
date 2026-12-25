#!/usr/bin/env python3
"""The production checks of a build, and its score.

    production_checks.py FEATURE [REPOSITORY] [--base BRANCH]

FEATURE is product/features/<feature-slug>. The script makes production-checks.md there, or
brings it up to date. The list of checks is the table in skills/production-checks/SKILL.md.

- It does the checks that a script can do, on the new code of the branch and on the feature's files.
- It keeps what qa-agent wrote in the other rows, as long as the commit is the same.
- A pass that names a test which is not in the build becomes open.
- A check that nobody did is open. n/a does not count. The score is pass / (pass + open).
"""

import argparse
import re
import sys
from pathlib import Path

import check_handoffs as ch  # it imports this module too, so use ch only inside functions
import pack_handoff as pack
import test_set

FILE = "production-checks.md"
SKILL = Path(__file__).resolve().parent.parent / "skills" / "production-checks" / "SKILL.md"
COLUMNS = ["ID", "Area", "What must be true", "Result", "Proof or reason", "Owner"]
PROBLEMS = "If something goes wrong"
NOT_DONE = ("open", "Nobody checked this yet", "qa-agent")
AGENTS = ("qa-agent", "development-agent")

SECRETS = [(re.compile(pattern, re.I if kind == "password or key" else 0), kind) for pattern, kind in (
    (r"-----BEGIN [A-Z ]*PRIVATE KEY", "private key"),
    (r"\b(AKIA|ASIA)[0-9A-Z]{16}\b", "AWS key"),
    (r"\bgh[pousr]_[A-Za-z0-9]{30,}|\bgithub_pat_\w{30,}", "GitHub token"),
    (r"\bxox[abprs]-[\w-]{10,}", "Slack token"),
    (r"\bAIza[\w-]{35}", "Google key"),
    (r"\b[rs]k[-_](live|proj|ant)[-_][\w-]{16,}", "API key"),
    (r"\beyJ[\w-]{10,}\.eyJ[\w-]{10,}\.", "login token"),
    (r"\w+://[^/\s:@'\"{}$<]+:[^/\s:@'\"{}$<]+@", "password in a link"),
    (r"(password|passwd|secret|token|api[_-]?key|private[_-]?key)\w*[\"']?\s*[:=]\s*[\"'][^\"'\s{}$<>]{8,}[\"']", "password or key"),
)]
MADE_UP = re.compile(r"example|change.?me|your[-_ ]|xxx|\*\*\*|fake|dummy|placeholder|made.?up|sample", re.I)
LEFTOVERS = re.compile(r"^(<{7}|>{7})( |$)|\bconsole\.log\(|^\s*debugger;?\s*$|\bbreakpoint\(\)|\bpdb\.set_trace\(|\bbinding\.pry\b|\b(TODO|FIXME)\b")
PACKAGES = re.compile(r"(^|/)(package(-lock)?\.json|yarn\.lock|pnpm-lock\.yaml|requirements[\w.-]*\.txt|pyproject\.toml|poetry\.lock|uv\.lock|Pipfile(\.lock)?"
                      r"|go\.(mod|sum)|Cargo\.(toml|lock)|Gemfile(\.lock)?|pom\.xml|build\.gradle(\.kts)?|composer\.(json|lock)|[\w.-]+\.csproj)$")
NO_PROOF = re.compile(r"\b(not (run|checked|tested|possible|available)|could ?n.t|could not|can ?not|can.t|looks (good|fine|ok)|should (be|work)|probably|assumed?|no tool)\b", re.I)


# ---------------------------------------------------------------- the new code


def new_code(repo, commit, base=None):
    """The changes that the branch adds: (changed files, [(file, line number, text)])."""
    start = pack.git(repo, "merge-base", pack.find_base(repo, base), commit)
    files = pack.git(repo, "diff", "--name-only", "--diff-filter=d", start, commit).splitlines()
    lines, file, number = [], "", 0
    for line in pack.git(repo, "diff", "--unified=0", "--no-color", "--no-ext-diff", start, commit).splitlines():
        if line.startswith("+++ "):
            file = line[4:].strip('"').removeprefix("b/")
        elif line.startswith("@@"):
            number = int(re.search(r"\+(\d+)", line).group(1))
        elif line.startswith("+"):
            lines.append((file, number, line[1:]))
            number += 1
    return files, lines


def find_secrets(lines):
    """Say where, never what: this file goes to other people."""
    found = []
    for file, n, text in lines:
        for pattern, kind in SECRETS:
            match = pattern.search(text)
            # A line can say that its password is made up. A real kind of key must have that in the key itself.
            if match and not MADE_UP.search(text if kind.startswith("password") else match.group()):
                found.append(f"{kind} in {file}:{n}")
                break
    return found


def code_checks(repo, commit, base):
    files, lines = new_code(repo, commit, base)
    secrets = find_secrets(lines)
    left = [f"{file}:{n}" for file, n, text in lines if LEFTOVERS.search(text) and not file.endswith((".md", ".txt"))]
    packages = [f for f in files if PACKAGES.search(f)]
    some = lambda found: ", ".join(found[:3]) + (f" and {len(found) - 3} more" if len(found) > 3 else "")
    size = f"{len(lines)} new lines in {len(files)} files"
    rows = {"SEC-1": ("open", some(secrets) + ". Remove it, and change the key: it is in the history of the branch", "development-agent") if secrets else ("pass", f"Script: no key in {size}", ""),
            "REL-3": ("open", f"Look at {some(left)}", "development-agent") if left else ("pass", f"Script: nothing in {size}", "")}
    if not packages:
        rows["SEC-2"] = ("pass", "Script: no package file changed", "")
    return rows


# ---------------------------------------------------------------- the feature's files


def file_checks(feature, evidence):
    header, table = ch.parse_table(ch.section(evidence, "Acceptance results"))
    results = [(ch.column(header, row, "Result") or "").strip().lower() for row in table]
    passed, suites = results.count("pass"), re.findall(r"(\d+) passed, (\d+) failed", ch.section(evidence, "Test results"))
    good, bad = sum(int(p) for p, _ in suites), sum(int(f) for _, f in suites)
    say = lambda ok, text, owner="development-agent": ("pass" if ok else "open", text, "" if ok else owner)
    rows = {"FUN-1": say(results and passed == len(results), f"QA: {passed} of {len(results)} pass", "qa-agent" if "pending" in results else "development-agent"),
            "FUN-2": say(good and not bad, f"QA: {good} passed, {bad} failed")}
    if test_set.target(feature) is None:
        return {**rows, **{name: ("n/a", "The spec needs no test set", "") for name in ("AI-1", "AI-2", "AI-3")}}
    log = test_set.rounds(feature)
    if not log:
        return {**rows, **{name: ("open", "No round ran the cases", "qa-agent") for name in ("AI-1", "AI-2", "AI-3")}}
    last = log[-1]
    both = [case for held in (False, True) for case in test_set.cases(feature, held)]
    must = sum(map(test_set.is_must, both))
    failed = sum(test_set.is_must(case) for case, _ in test_set.failing(feature, last["Round"]))
    parts = [test_set.score(test_set.results(feature, held, last["Round"])) for held in (False, True)]
    reached = all(ok >= test_set.target(feature) * total - 1e-9 for ok, total in parts)
    rows["AI-1"] = say(reached, f"Last round: {last['Known cases']} known and {last['Held-back cases']} held-back cases, target {test_set.target(feature):.0%}")
    rows["AI-2"] = say(not failed, f"Last round: {must - failed} of {must} pass")
    if any(case["check"] == "judge" for case in both):
        read = len(test_set.human_marks(feature, log))
        rows["AI-3"] = say(read, f"A person read {read} outputs", test_set.slice_field(feature, "Judged by") or "Product Lead")
    else:
        rows["AI-3"] = ("n/a", "A script can check every case", "")
    return rows


# ---------------------------------------------------------------- production-checks.md


def the_list():
    """(ID, area, what must be true, how) for each check."""
    return [tuple(row[:4]) for row in ch.parse_table(ch.section(ch.read(SKILL), "The checks"))[1]]


def read_rows(text):
    """The rows of a file: {ID: {column: value}}."""
    header, table = ch.parse_table(ch.section(text, "Checks"))
    return {row[0]: {**dict.fromkeys(COLUMNS, ""), **dict(zip(header, row))} for row in table if row and row[0]}


def score_line(rows):
    results = [row["Result"].strip().lower() for row in rows]
    passed, counted = results.count("pass"), len(results) - results.count("n/a")
    # Round down: 100% means that nothing is open.
    return f"{passed} of {counted} checks pass ({100 * passed // max(counted, 1)}%)"


def open_checks(text):
    return [row for row in read_rows(text).values() if row["Result"].strip().lower() == "open"]


def update(feature, repo, base=None):
    feature = Path(feature)
    if not (feature / "delivery-evidence.md").is_file():
        raise pack.NotReady("There is no delivery-evidence.md. Run /agentic-pm:develop first.")
    evidence = ch.read(feature / "delivery-evidence.md")
    commit = ch.field(evidence, "Build", "Commit").strip("`")
    path = feature / FILE
    old_text = ch.read(path) if path.is_file() else ""
    old = read_rows(old_text) if ch.field(old_text, "Build", "Commit") == commit else {}  # another build: check again
    done = file_checks(feature, evidence)
    if ch.field(evidence, "Build", "Branch").lower().startswith("n/a"):
        done.update({name: ("n/a", "No repository", "") for name in ("SEC-1", "SEC-2", "REL-3")})
    elif repo is None:
        raise pack.NotReady("The build is on a branch. Name its repository.")
    else:
        done.update(code_checks(repo, commit, base))
    rows = {}
    for name, area, what, _ in the_list():
        before = old.get(name)
        result = done.get(name) or ((before["Result"], before["Proof or reason"], before["Owner"]) if before else NOT_DONE)
        rows[name] = dict(zip(COLUMNS, (name, area, what, *result)))
    rows.update({name: row for name, row in old.items() if name not in rows})  # the company's own checks
    for name, row in rows.items():
        if name in done or repo is None or row["Result"].lower() != "pass":
            continue
        gone = [t for t in re.findall(r"\btest_\w+", row["Proof or reason"]) if not pack.git(repo, "grep", "-lw", t, commit, ok=(0, 1))]
        if gone:
            row.update({"Result": "open", "Proof or reason": f"{gone[0]} is not in the build", "Owner": "qa-agent"})
    problems = ch.section(old_text, PROBLEMS).strip() or "| What people see | Likely cause | What to do first |\n|-----------------|--------------|------------------|"
    table = [f"| {' | '.join(COLUMNS)} |", "|" + "|".join("-" * (len(c) + 2) for c in COLUMNS) + "|"]
    table += ["| " + " | ".join(row[c].replace("|", "\\|") for c in COLUMNS) + " |" for row in rows.values()]
    path.write_text("\n".join([f"# Production checks: {feature.name}", "", "## Build", "", f"- Commit: {commit}", f"- Score: {score_line(rows.values())}", "",
                               "## Checks", "", *table, "", f"## {PROBLEMS}", "", problems, ""]), encoding="utf-8")
    return ch.read(path)


# ---------------------------------------------------------------- for check_handoffs.py


def check(feature, docs, issues):
    """READY needs these checks, for this build. What is open has a reason and a person who takes it."""
    evidence = docs.get("delivery-evidence", "")
    if ch.decision_value(evidence, "Verdict") != "READY":
        return
    path = Path(feature) / FILE
    if not path.is_file():
        if ch.decision_value(docs.get("gate-b-decision", ""), "Decision") in (None, "PENDING"):  # an older build that passed Gate B needs nothing
            issues.append(ch.Issue("NO_PRODUCTION_CHECKS", FILE, "Verdict is READY but nobody did the production checks."))
        return

    def add(code, message):
        issues.append(ch.Issue(code, FILE, message))

    text = ch.read(path)
    rows, built = read_rows(text), ch.field(evidence, "Build", "Commit").strip("`")
    if ch.field(text, "Build", "Commit") != built:
        add("CHECKS_OF_OTHER_BUILD", f"The checks are for {ch.field(text, 'Build', 'Commit')}, but QA verified {built}.")
    for name in [c[0] for c in the_list() if c[0] not in rows]:
        add("CHECK_MISSING", f"{name} is not in the table.")
    for name, row in rows.items():
        result, reason, owner = row["Result"].strip().lower(), row["Proof or reason"].strip(), row["Owner"].strip()
        if result not in ("pass", "open", "n/a"):
            add("BAD_CHECK", f"{name}: Result is '{row['Result']}'. Use pass, open or n/a.")
        elif not reason or (result == "pass" and NO_PROOF.search(reason)):
            add("CHECK_NOT_PROVEN", f"{name} says {result}, but '{reason}' does not prove it. A check that nobody could run is open.")
        elif result == "open" and (not owner or ch.is_agent_name(owner)):
            add("OPEN_FOR_AGENT" if owner else "OPEN_WITHOUT_OWNER", f"{name} is open: {reason}. " + (f"{owner} must do it before READY." if owner else "Name the person who takes it."))
    if ch.field(text, "Build", "Score") != score_line(rows.values()):
        add("WRONG_SCORE", f"The score must be: {score_line(rows.values())}.")
    if not ch.parse_table(ch.section(text, PROBLEMS))[1]:
        add("NO_PROBLEM_GUIDE", f"'{PROBLEMS}' is empty. Write what can really fail, how people see it, and what to do first.")


def main(argv):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("feature")
    p.add_argument("repository", nargs="?")
    p.add_argument("--base", help="The branch that engineers merge into. Default: the remote's default branch")
    a = p.parse_args(argv)
    try:
        text = update(a.feature, a.repository, a.base)
    except pack.NotReady as why:
        print(f"Stopped: {why}", file=sys.stderr)
        return 1
    print(ch.field(text, "Build", "Score"))
    for row in open_checks(text):
        print(f"  open  {row['ID']} {row['What must be true']}: {row['Proof or reason']} ({row['Owner']})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
