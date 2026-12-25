#!/usr/bin/env python3
"""The test set of a feature: its cases, their results and the log of the improvement rounds.

    test_set.py add FEATURE NEW_CASES.csv --by NAME      Add cases and hold back one in three
    test_set.py run FEATURE [REPOSITORY] --change TEXT   Run every case, then say: keep or undo
    test_set.py mark FEATURE MARKS.csv --by NAME         Add a person's or the agent's marks
    test_set.py page FEATURE                             Make the page where a person reads the outputs
    test_set.py promptfoo FEATURE [REPOSITORY]           Write a Promptfoo config with the known cases

FEATURE is product/features/<feature-slug>. Its test-set/ folder holds:

    cases.csv             the known cases: the development agent sees them
    held-back/cases.csv   the held-back cases: it never sees them
    results-<n>.csv       round n, and the same file in held-back/
    rounds.md             the log

A case has these columns:

    id          given by `add`
    about       the topic, for example "missing cost basis"
    from        a finding (E-3), a person, "round 2", or "made up"
    input       what the feature gets
    check       is, contains, not or judge
    expected    the output; one part on each line for contains and not; for judge, what a good output does
    must pass   yes for a case that may never fail

`run` starts the command behind "- Run a case:" in delivery-evidence.md once for each
case, with the input as the next argument. What the command prints is the output.
"""

import argparse
import csv
import json
import re
import shlex
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import check_handoffs as ch  # it imports this module too, so use ch only inside functions

CASE = ["id", "about", "from", "input", "check", "expected", "must pass"]
RESULT = ["case", "result", "by", "failure", "note", "agent", "output"]
CHECKS = ("is", "contains", "not", "judge")
HELD = "held-back"
HOLD_BACK_ONE_IN = 3
MAY_FALL = 0.05  # a held-back score that falls by more than this is not chance
STOP_AFTER = 3  # rounds in a row with no gain
SECONDS = 120  # for one case
AT_ONCE = 4
PAGE = Path(__file__).resolve().parent.parent / "references" / "review-page.html"


class Problem(Exception):
    pass


# ---------------------------------------------------------------- files


def read_csv(path):
    if not path.is_file():
        return []
    with path.open(newline="", encoding="utf-8-sig") as f:
        return [{k: (v or "").strip() for k, v in row.items() if k} for row in csv.DictReader(f)]


def write_csv(path, columns, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, columns, extrasaction="ignore", restval="", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def folder(feature, held):
    return Path(feature) / "test-set" / (HELD if held else "")


def cases(feature, held):
    return read_csv(folder(feature, held) / "cases.csv")


def results(feature, held, n):
    return {row["case"]: row for row in read_csv(folder(feature, held) / f"results-{n}.csv")}


def log_path(feature):
    return Path(feature) / "test-set" / "rounds.md"


def rounds(feature):
    """The log as dicts: Round, Change, Known cases, Held-back cases, Decision, Commit."""
    if not log_path(feature).is_file():
        return []
    header, rows = ch.parse_table(ch.section(ch.read(log_path(feature)), "Rounds"))
    return [dict(zip(header, row)) for row in rows]


def slice_field(feature, label):
    path = Path(feature) / "product-slice.md"
    return ch.field(ch.read(path), "Test set", label) if path.is_file() else ""


def target(feature):
    """The share of cases that must pass, such as 0.9. None when the feature needs no test set."""
    match = re.search(r"(\d+(?:\.\d+)?)\s*%", slice_field(feature, "Target"))
    return float(match.group(1)) / 100 if match else None


def write_log(feature, rows, checked_by=None):
    known, held = cases(feature, False), cases(feature, True)
    everything = known + held
    made_up = sum(c["from"].lower().startswith("made up") for c in everything)
    must = sum(is_must(c) for c in everything)
    old = ch.read(log_path(feature)) if log_path(feature).is_file() else ""
    checked = checked_by or (re.findall(r"^- Checked by: (.*)$", old, re.M) or ["nobody yet"])[0]
    lines = [
        f"# Test set: {Path(feature).name}", "",
        f"- Cases: {len(everything)}. {len(everything) - made_up} come from people and research, {made_up} are made up.",
        f"- Held back: {len(held)}. The development agent sees only the other {len(known)}.",
        f"- Target: {target(feature) or 0:.0%} of the known cases and of the held-back cases. {must} cases must always pass.",
        f"- Checked by: {checked}",
        f"- Outputs read by a person: {read_by_people(feature, rows)}", "",
        "## Rounds", "",
        "| Round | Change | Known cases | Held-back cases | Decision | Commit |",
        "|-------|--------|-------------|-----------------|----------|--------|",
    ]
    lines += ["| " + " | ".join(row[c].replace("|", "\\|") for c in ("Round", "Change", "Known cases", "Held-back cases", "Decision", "Commit")) + " |" for row in rows]
    log_path(feature).parent.mkdir(parents=True, exist_ok=True)
    log_path(feature).write_text("\n".join(lines) + "\n", encoding="utf-8")


def human_marks(feature, rows):
    """The marks that people gave, in any round. An output that did not change counts once."""
    everything = [r for row in rows for held in (False, True) for r in results(feature, held, row["Round"]).values()]
    return list({(r["case"], r["output"]): r for r in everything if r["by"] not in ("", "check", "agent")}.values())


def read_by_people(feature, rows):
    if not any(c["check"] == "judge" for held in (False, True) for c in cases(feature, held)):
        return "n/a: a script can check every case"
    read = human_marks(feature, rows)
    both = [r for r in read if r["agent"]]
    agrees = f". The agent gave the same mark on {sum(r['agent'] == r['result'] for r in both)} of {len(both)}" if both else ""
    return f"{len(read)}{' (' + ', '.join(sorted({r['by'] for r in read})) + ')' if read else ''}{agrees}"


# ---------------------------------------------------------------- cases


def is_must(case):
    return case.get("must pass", "").lower() == "yes"


def case_problems(rows):
    seen = set()
    for n, case in enumerate(rows, start=2):
        name = case.get("id") or f"line {n}"
        missing = [c for c in CASE[1:6] if not case.get(c) and c != "input"]
        if missing:
            yield f"{name} has no {', '.join(missing)}."
        elif case["check"] not in CHECKS:
            yield f"{name}: check is '{case['check']}'. Use {', '.join(CHECKS)}."
        if case.get("id") in seen:
            yield f"{name} is there twice."
        seen.add(case.get("id") or name)


def add(feature, path, by=None):
    """Give each new case an ID. Hold back every third one, spread over the topics."""
    new = read_csv(Path(path))
    if not new:
        raise Problem(f"{path} has no cases.")
    problems = list(case_problems([{**c, "id": ""} for c in new]))
    if problems:
        raise Problem("\n".join(problems))
    old = {held: cases(feature, held) for held in (False, True)}
    have = {(c["input"], c["check"], c["expected"]) for rows in old.values() for c in rows}
    new = [c for c in new if (c["input"], c["check"], c["expected"]) not in have]
    last = max((int(c["id"].partition("-")[2]) for rows in old.values() for c in rows), default=0)
    for n, case in enumerate(new, start=last + 1):
        case["id"] = f"C-{n:02d}"
    # By topic, so that both parts test the same things. The agent that writes the cases does not choose.
    for n, case in enumerate(sorted(new, key=lambda c: (c["about"].lower(), c["id"])), start=1):
        old[n % HOLD_BACK_ONE_IN == 0].append(case)
    for held, rows in old.items():
        write_csv(folder(feature, held) / "cases.csv", CASE, sorted(rows, key=lambda c: c["id"]))
    write_log(feature, rounds(feature), by)
    print(f"{len(new)} new cases. Known: {len(old[False])}. Held back: {len(old[True])}.")


# ---------------------------------------------------------------- one round


def one_line(text):
    return " ".join(text.split())


def judge(case, output):
    """Return (result, note) for one output."""
    kind, out = case["check"], one_line(output)
    parts = [one_line(line) for line in case["expected"].splitlines() if line.strip()]
    if kind == "judge":
        return "open", ""
    if kind == "is":
        return ("pass", "") if out == one_line(case["expected"]) else ("fail", "the output is not what was expected")
    wrong = [p for p in parts if (p in out) == (kind == "not")]
    words = "should not be in the output" if kind == "not" else "is not in the output"
    return ("fail", f"'{wrong[0]}' {words}") if wrong else ("pass", "")


def run_case(command, where, case, times):
    """Run one case. It passes only when it passes every time."""
    outputs, answers = [], []
    for _ in range(times):
        try:
            done = subprocess.run([*command, case["input"]], cwd=where, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=SECONDS)
        except subprocess.TimeoutExpired:
            outputs.append("")
            answers.append(("fail", f"no output after {SECONDS} seconds"))
            continue
        outputs.append(done.stdout.strip())
        answers.append(judge(case, done.stdout) if done.returncode == 0 else ("fail", "it crashed: " + (done.stderr.strip().splitlines() or ["no message"])[-1]))
    failed = [a for a in answers if a[0] == "fail"]
    result, note = failed[0] if failed else answers[0]
    if failed and len(failed) < times:
        note = f"failed {len(failed)} of {times} times: {note}"
    return {"case": case["id"], "result": result, "by": "" if result == "open" else "check", "failure": case["about"] if failed else "",
            "note": note, "output": "\n---\n".join(dict.fromkeys(outputs))}


def keep_marks(feature, held, n, new):
    """An output that a person or the agent already marked, and that did not change, keeps its mark."""
    for earlier in range(n - 1, -1, -1):
        for name, old in results(feature, held, earlier).items():
            row = new.get(name)
            if row and row["result"] == "open" and old["result"] != "open" and old["by"] != "check" and old["output"] == row["output"]:
                row.update(old)


def place(feature, repo):
    """Where the build is: (command, folder, commit, tree)."""
    import pack_handoff

    path = Path(feature) / "delivery-evidence.md"
    evidence = ch.read(path) if path.is_file() else ""
    command = ch.field(evidence, "Build", "Run a case").strip("`")
    if not command or command.lower().startswith("n/a"):
        raise Problem("delivery-evidence.md has no command behind '- Run a case:' in Build.")
    if ch.field(evidence, "Build", "Branch").lower().startswith("n/a"):
        commit = ch.field(evidence, "Build", "Commit")
        return shlex.split(command), Path(feature) / "build", commit, None
    if repo is None:
        raise Problem("The build is on a branch. Name its repository.")
    try:
        if pack_handoff.uncommitted(repo, feature):
            raise Problem("Some changes are not committed. Commit them first, so that the score belongs to one commit.")
        commit, tree = (pack_handoff.git(repo, "rev-parse", ref) for ref in ("HEAD", "HEAD^{tree}"))
    except pack_handoff.NotReady as why:
        raise Problem(str(why))
    return shlex.split(command), Path(repo), commit[:10], tree


def score(part):
    return sum(r["result"] == "pass" for r in part.values()), len(part)


def failing(feature, n, held=(False, True)):
    """The cases that fail in round n: (case, result) pairs, the ones that must always pass first."""
    pairs = [(c, results(feature, h, n).get(c["id"])) for h in held for c in cases(feature, h)]
    return sorted([(c, r) for c, r in pairs if r and r["result"] == "fail"], key=lambda p: not is_must(p[0]))


def best_round(rows):
    """The newest round whose build we kept."""
    return next((r for r in reversed(rows) if not r["Decision"].startswith(("Undo", "Open"))), None)


def decide(feature, n, best, same_build):
    """Keep a change only if it helps, breaks no case that must pass, and does not only fit the known cases."""
    now = {held: results(feature, held, n) for held in (False, True)}
    waiting = sum(r["result"] == "open" for part in now.values() for r in part.values())
    if waiting:
        return f"Open: {waiting} outputs to judge" + (" (same build)" if same_build else "")
    if best is None:
        return "Baseline"
    if same_build:
        return f"Same build as round {best['Round']}"
    old = {held: results(feature, held, best["Round"]) for held in (False, True)}
    lost = [c["id"] for held in (False, True) for c in cases(feature, held) if is_must(c)
            and old[held].get(c["id"], {}).get("result") == "pass" and now[held].get(c["id"], {}).get("result") != "pass"]
    if lost:
        return "Undo: a case that must always pass fails"
    shared = now[True].keys() & old[True].keys()
    was, is_now = (sum(part[True][c]["result"] == "pass" for c in shared) for part in (old, now))
    if shared and (was - is_now) / len(shared) > MAY_FALL:
        return "Undo: the held-back cases got worse"
    still = {c["id"] for c in cases(feature, False)}
    if score(now[False])[0] <= sum(r["result"] == "pass" for name, r in old[False].items() if name in still):
        return "Undo: no gain"
    return "Keep"


def refresh(feature, rows, same_build):
    """Write the scores and the decision of the last round into the log."""
    last = rows[-1]
    for column, held in (("Known cases", False), ("Held-back cases", True)):
        last[column] = "{} of {}".format(*score(results(feature, held, last["Round"])))
    last["Decision"] = decide(feature, int(last["Round"]), best_round(rows[:-1]), same_build)
    write_log(feature, rows)


def run(feature, repo, change, times):
    if not cases(feature, False):
        raise Problem("There are no cases. Add them first.")
    command, where, commit, tree = place(feature, repo)
    rows = rounds(feature)
    n = len(rows)
    for held in (False, True):
        with ThreadPoolExecutor(AT_ONCE) as pool:
            new = {r["case"]: r for r in pool.map(lambda c: run_case(command, where, c, times), cases(feature, held))}
        keep_marks(feature, held, n, new)
        write_csv(folder(feature, held) / f"results-{n}.csv", RESULT, new.values())
    rows.append({"Round": str(n), "Change": one_line(change), "Commit": commit, "Known cases": "", "Held-back cases": "", "Decision": ""})
    refresh(feature, rows, same_as_best(rows, repo, tree))
    report(feature)


def same_as_best(rows, repo, tree):
    import pack_handoff

    best = best_round(rows[:-1])
    return bool(best and tree) and pack_handoff.git(repo, "rev-parse", "--quiet", "--verify", f"{best['Commit']}^{{tree}}", ok=(0, 1)) == tree


def met(feature, n):
    """True when both scores reach the target and every case that must pass does."""
    parts = [score(results(feature, held, n)) for held in (False, True)]
    return all(passed >= (target(feature) or 1) * total - 1e-9 for passed, total in parts) and not any(is_must(c) for c, _ in failing(feature, n))


def next_step(feature):
    rows = rounds(feature)
    last, best = rows[-1], best_round(rows)
    if last["Decision"].startswith("Open"):
        return "Judge the open outputs, then add the marks."
    undo = f"First undo this round: git revert --no-edit {best['Commit']}..HEAD. " if last["Decision"].startswith("Undo") else ""
    if met(feature, best["Round"]):
        return undo + "The target is met."
    if len(rows) > STOP_AFTER and all(r["Decision"].startswith("Undo") for r in rows[-STOP_AFTER:]):
        return undo + f"Stop. {STOP_AFTER} rounds in a row gave no gain. A person decides what to do."
    known = failing(feature, best["Round"], (False,))
    if not known:
        topics = sorted({c["about"] for c, _ in failing(feature, best["Round"], (True,))})
        return undo + f"Every known case passes, but held-back cases fail. Add new cases about: {', '.join(topics)}."
    groups = {}
    for case, result in known:
        groups.setdefault((not is_must(case), result["failure"] or case["about"]), []).append(case["id"])
    (soft, name), ids = min(groups.items(), key=lambda g: (g[0][0], -len(g[1])))
    return undo + f"Next change: {name} ({', '.join(ids)}{'' if soft else ', must always pass'})."


def report(feature):
    rows = rounds(feature)
    last, best = rows[-1], best_round(rows[:-1])
    print(f"Round {last['Round']}: {last['Change']}")
    for column in ("Known cases", "Held-back cases"):
        print(f"  {column:<16} {last[column]}" + (f"   (round {best['Round']}: {best[column]})" if best else ""))
    print(f"Decision: {last['Decision']}\n{next_step(feature)}")


# ---------------------------------------------------------------- marks of a person or the agent


def mark(feature, path, by):
    rows = rounds(feature)
    marks = {m["case"]: m for m in read_csv(Path(path)) if m.get("result")}
    if not rows or not marks:
        raise Problem("There is no round yet." if not rows else f"{path} has no marks.")
    wrong = [f"{name}: result is '{m['result']}'. Use pass or fail." for name, m in marks.items() if m["result"] not in ("pass", "fail")]
    judged = {c["id"]: c for held in (False, True) for c in cases(feature, held) if c["check"] == "judge"}
    wrong += [f"{name} is not a case that someone judges." for name in marks if name not in judged]
    if wrong:
        raise Problem("\n".join(wrong))
    n = rows[-1]["Round"]
    for held in (False, True):
        part = results(feature, held, n)
        for name in part.keys() & marks.keys():
            new, row = marks[name], part[name]
            if by == "agent":
                row["agent"] = new["result"]
            if by != "agent" or row["by"] in ("", "agent"):  # a person's mark wins
                failure = new.get("failure") or judged[name]["about"]
                row.update(result=new["result"], by=by, note=new.get("note", ""), failure=failure if new["result"] == "fail" else "")
        write_csv(folder(feature, held) / f"results-{n}.csv", RESULT, part.values())
    refresh(feature, rows, "same build" in rows[-1]["Decision"].lower())
    report(feature)


def page(feature):
    """One file for the browser. It does not show the agent's marks, so that they do not lead the person."""
    rows = rounds(feature)
    if not rows:
        raise Problem("There is no round yet.")
    outputs = [{"case": c["id"], "about": c["about"], "input": c["input"], "good": c["expected"], "output": r["output"]}
               for held in (False, True) for c in cases(feature, held) if c["check"] == "judge"
               for r in [results(feature, held, rows[-1]["Round"]).get(c["id"])] if r]
    if not outputs:
        raise Problem("A script can check every case. There is nothing to read.")
    data = {"feature": Path(feature).name, "round": rows[-1]["Round"], "good": slice_field(feature, "Good means"), "outputs": outputs}
    path = folder(feature, True) / "review.html"
    path.write_text(PAGE.read_text(encoding="utf-8").replace("{/*DATA*/}", json.dumps(data, ensure_ascii=False).replace("</", "<\\/")), encoding="utf-8")
    print(path)


# ---------------------------------------------------------------- other tools


def promptfoo(feature, repo):
    command, where, _, _ = place(feature, repo)
    kinds = {"is": "equals", "contains": "contains-all", "not": "not-contains-any", "judge": "llm-rubric"}
    tests = []
    for case in cases(feature, False):
        parts = [line.strip() for line in case["expected"].splitlines() if line.strip()]
        tests.append({"description": f"{case['id']} {case['about']}", "vars": {"input": case["input"]},
                      "assert": [{"type": kinds[case["check"]], "value": parts if case["check"] in ("contains", "not") else case["expected"]}]})
    config = {"description": f"Test set: {Path(feature).name}", "prompts": ["{{input}}"],
              "providers": [{"id": f"exec:{shlex.join(command)}", "label": "this build", "config": {"basePath": str(Path(where).resolve())}}], "tests": tests}
    path = folder(feature, False) / "promptfooconfig.json"
    path.write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"cd {shlex.quote(str(Path(where).resolve()))} && npx promptfoo@latest eval -c {shlex.quote(str(path.resolve()))}")


# ---------------------------------------------------------------- for check_handoffs.py


def check(feature, docs, issues):
    """The slice says if a test set is needed. READY needs a score at the target, for the commit that QA verified."""
    def add_issue(code, file, message):
        issues.append(ch.Issue(code, file, message))

    body = ch.section(docs.get("product-slice", ""), "Test set")
    if not body or re.search(r"^n/a: \S", body, re.M):  # a missing section has its own message
        return
    for label, pattern, what in (("Good means", r"\S", "says what a person who does this job would accept."), ("Target", r"\d\s*%", "names the share of the cases that must pass, such as 90%."),
                                 ("Never", r"\S", "says what may not happen in any case."), ("Judged by", r"\S", "names the person who says if an output is good.")):
        if not re.search(pattern, slice_field(feature, label)):
            add_issue("NO_TEST_TARGET", "product-slice.md", f"'- {label}:' in Test set {what}")
    if "delivery-evidence" not in docs or target(feature) is None:
        return
    known, held = cases(feature, False), cases(feature, True)
    if not known or not held:
        add_issue("NO_CASES", "test-set/cases.csv", "The slice asks for a test set, but it has no known cases or no held-back cases.")
        return
    for problem in case_problems(known + held):
        add_issue("BAD_CASE", "test-set/cases.csv", problem)
    if not ch.field(docs["delivery-evidence"], "Build", "Run a case"):
        add_issue("NO_CASE_COMMAND", "delivery-evidence.md", "'- Run a case:' in Build is empty. Name the command that runs one test case.")
    evidence, rows = docs["delivery-evidence"], rounds(feature)
    if ch.decision_value(evidence, "Verdict") != "READY":
        return
    if not rows:
        add_issue("CASES_NOT_RUN", "test-set/rounds.md", "Verdict is READY but no round ran the cases.")
        return
    last, built = rows[-1], ch.field(evidence, "Build", "Commit").strip("`")
    parts = [results(feature, False, last["Round"]), results(feature, True, last["Round"])]
    done = [r for part in parts for r in part.values()]
    if {c["id"] for c in known + held} - {r["case"] for r in done}:
        add_issue("CASES_NOT_RUN", "test-set/rounds.md", f"Round {last['Round']} did not run every case.")
    if last["Decision"].startswith("Undo") or not (built.startswith(last["Commit"]) or last["Commit"].startswith(built)):
        add_issue("SCORE_OF_OTHER_BUILD", "test-set/rounds.md", f"Round {last['Round']} ({last['Decision']}) scored {last['Commit']}, but QA verified {built}. Run the cases on this build.")
    if any(r["result"] == "open" for r in done):
        add_issue("CASES_NOT_JUDGED", "test-set/rounds.md", "Some outputs of the last round are not judged.")
    if any(c["check"] == "judge" for c in known + held) and not human_marks(feature, rows):
        add_issue("NOBODY_READ", "test-set/rounds.md", "Only an agent judged the outputs. A person reads some of them before READY.")
    if any(is_must(c) for c, _ in failing(feature, last["Round"])):
        add_issue("MUST_PASS_FAILS", "test-set/rounds.md", "Verdict is READY but a case that must always pass fails.")
    elif not met(feature, last["Round"]):
        add_issue("BELOW_TARGET", "test-set/rounds.md", f"{last['Known cases']} known and {last['Held-back cases']} held-back cases pass. The target is {target(feature):.0%}.")
    stated = re.findall(r"\d+ of \d+", ch.field(evidence, "Test results", "Test set"))[:2]
    if stated != ["{} of {}".format(*score(part)) for part in parts]:
        add_issue("SCORE_NOT_STATED", "delivery-evidence.md", f"'- Test set:' in Test results must say {last['Known cases']} known cases and {last['Held-back cases']} held-back cases.")


def main(argv):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="action", required=True, metavar="ACTION")
    for name, args in (("add", ("cases",)), ("run", ("repo?",)), ("mark", ("marks",)), ("page", ()), ("promptfoo", ("repo?",))):
        s = sub.add_parser(name)
        for arg in ("feature", *args):
            s.add_argument(arg.rstrip("?"), nargs="?" if arg.endswith("?") else None)
        if name == "add":
            s.add_argument("--by", help="The person who looked at the cases")
        if name == "run":
            s.add_argument("--change", required=True, help="What this round changed, in a few words")
            s.add_argument("--times", type=int, default=1, help="Run each case more than once. Use 3 when a model writes the output")
        if name == "mark":
            s.add_argument("--by", required=True, help="The person's name, or 'agent'")
    a = p.parse_args(argv)
    try:
        if a.action == "add":
            add(a.feature, a.cases, a.by)
        elif a.action == "run":
            run(a.feature, a.repo, a.change, max(1, a.times))
        elif a.action == "mark":
            mark(a.feature, a.marks, a.by)
        elif a.action == "page":
            page(a.feature)
        else:
            promptfoo(a.feature, a.repo)
    except Problem as why:
        print(f"Stopped: {why}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
