"""Replays the sample's improvement rounds, and tries test_set.py on tiny builds. Used by run_evals.py.

The sample is evals/expected/transition-intake/engineer: test-set/ holds the cases, rounds/ holds the
file that changed in each round, and intake-app/ is the build after the last one.
"""

import csv
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "plugins" / "agentic-pm" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import check_handoffs as ch  # noqa: E402

SAMPLE = ROOT / "evals" / "expected" / "transition-intake"
ENGINEER = SAMPLE / "engineer"
CHANGES = ["First version", "Find the header below other lines", "Leave out symbols that we do not know", "Leave out the lines with a total"]
SAMPLE_COMMITS = ["rounds/0-files.py", "rounds/1-files.py", "rounds/2-files.py", "n/a: reference build"]
UNDO = re.compile(r"git (revert --no-edit \w+\.\.HEAD)")


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=eval", "-c", "user.email=eval@example.com", *args], check=True, capture_output=True, text=True).stdout.strip()


def tool(*args):
    """What test_set.py prints."""
    done = subprocess.run([sys.executable, str(SCRIPTS / "test_set.py"), *map(str, args)], capture_output=True, text=True)
    return done.stdout + done.stderr


def replay(tmp):
    """Build the sample in four rounds, from its cases alone. Return (feature, what the script said in each round)."""
    feature, repo = tmp / "product" / "features" / SAMPLE.name, tmp / "app"
    shutil.copytree(SAMPLE, feature, ignore=shutil.ignore_patterns("engineer"))
    shutil.copy(ENGINEER / "gate-a-decision.md", feature)
    shutil.copy(ENGINEER / "delivery-evidence-pending.md", feature / "delivery-evidence.md")
    for name in ("cases.csv", "held-back/cases.csv"):
        (feature / "test-set" / name).parent.mkdir(exist_ok=True)
        shutil.copy(ENGINEER / "test-set" / name, feature / "test-set" / name)
    tool("add", feature, ENGINEER / "test-set" / "cases.csv", "--by", "Transition analyst (sample)")  # nothing new: it only signs the log
    shutil.copytree(ENGINEER / "intake-app", repo, ignore=shutil.ignore_patterns("__pycache__"))
    git(repo, "init", "-q", "-b", "main")
    said = []
    for n, change in enumerate(CHANGES):
        undo = UNDO.search(said[-1]) if said else None
        if undo:
            git(repo, *undo.group(1).split())
        source = ENGINEER / "rounds" / f"{n}-files.py"
        shutil.copy(source if source.is_file() else ENGINEER / "intake-app" / "intake" / "files.py", repo / "intake" / "files.py")
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", change)
        said.append(tool("run", feature, repo, "--change", change))
    return feature, repo, said


def as_sample(feature):
    """The log with the places of the sample's files instead of the commits of this run."""
    lines = (feature / "test-set" / "rounds.md").read_text(encoding="utf-8").splitlines()
    for n, place in enumerate(SAMPLE_COMMITS):
        row = n - len(SAMPLE_COMMITS)
        lines[row] = re.sub(r"\| \w+ \|$", f"| {place} |", lines[row])
    return "\n".join(lines) + "\n"


def sample_rounds(tmp):
    """The build gets better over three rounds, one bad change is undone, and the files in evals/expected/ say so."""
    feature, repo, said = replay(tmp)
    decisions = [re.search(r"Decision: (.*)", s).group(1) for s in said]
    last = ("results-3.csv", "held-back/results-3.csv")
    fails = [row["case"] for f in last for row in csv.DictReader((feature / "test-set" / f).open(newline="")) if row["result"] == "fail"]
    known_issues = ch.section((ENGINEER / "delivery-evidence.md").read_text(encoding="utf-8"), "Known issues")
    return (decisions == ["Baseline", "Keep", "Undo: a case that must always pass fails", "Keep"] and "The target is met." in said[-1]
            and as_sample(feature) == (ENGINEER / "test-set" / "rounds.md").read_text(encoding="utf-8")
            and all((feature / "test-set" / f).read_text() == (ENGINEER / "test-set" / f).read_text() for f in last)
            and fails and all(case in known_issues for case in fails))


# ---------------------------------------------------------------- tiny builds: `case.py` is the whole feature


SLICE = "# Product Slice: x\n\n## Test set\n\n- Good means: it repeats the word\n- Target: {target}\n- Never: it says no\n- Judged by: Jana\n"
EVIDENCE = "# Delivery evidence: x\n\n## Build\n\n- Branch: n/a: no repository\n- Commit: {commit}\n- Run a case: {python} case.py\n"


class Tiny:
    """A feature with no repository. Its build prints what `answer` makes of the input."""

    def __init__(self, tmp, cases, target="90%"):
        self.feature = tmp / "tiny"
        (self.feature / "build").mkdir(parents=True)
        (self.feature / "product-slice.md").write_text(SLICE.format(target=target))
        self.write(cases)
        self.said = tool("add", self.feature, self.new)

    def write(self, cases):
        self.new = self.feature / "new.csv"
        with self.new.open("w", newline="") as f:
            csv.writer(f).writerows([["about", "from", "input", "check", "expected", "must pass"], *cases])

    def run(self, answer, commit="n/a: no repository", *more):
        (self.feature / "build" / "case.py").write_text(f"import sys\nword = sys.argv[1]\nprint({answer})\n")
        (self.feature / "delivery-evidence.md").write_text(EVIDENCE.format(commit=commit, python=sys.executable))
        return tool("run", self.feature, "--change", answer, *more)

    def mark(self, marks, by):
        (self.feature / "marks.csv").write_text("case,result,failure,note\n" + "".join(f"{case},{result},,{result}\n" for case, result in marks.items()))
        return tool("mark", self.feature, self.feature / "marks.csv", "--by", by)

    def ids(self, held):
        path = self.feature / "test-set" / ("held-back" if held else "") / "cases.csv"
        return [row["id"] for row in csv.DictReader(path.open(newline=""))]

    def log(self):
        return (self.feature / "test-set" / "rounds.md").read_text(encoding="utf-8")


def words(count, check="is", topics=3):
    """Cases that want their own input back."""
    return [[f"topic {n % topics}", "made up", f"w{n}", check, f"w{n}", ""] for n in range(count)]


def splits_by_topic(tmp):
    """One case in three is held back, one from each topic. The same cases again change nothing."""
    tiny = Tiny(tmp, words(9))
    again = tool("add", tiny.feature, tiny.new)
    topics = {int(i[2:]) % 3 for i in tiny.ids(True)}
    return "Known: 6. Held back: 3." in tiny.said and "0 new cases. Known: 6. Held back: 3." in again and len(topics) == 3


def refuses_bad_cases(tmp):
    """A case with no answer, or with a check that does not exist, is not added."""
    tiny = Tiny(tmp, [["a", "made up", "x", "is", "", ""], ["a", "made up", "x", "feels good", "x", ""]])
    return "line 2 has no expected." in tiny.said and "check is 'feels good'" in tiny.said and not (tiny.feature / "test-set").exists()


def held_back_wins(tmp):
    """A change that fits the known cases and breaks the held-back ones is undone, also when the known score goes up."""
    tiny = Tiny(tmp, words(9))
    known, held = tiny.ids(False), tiny.ids(True)
    inputs = {f"C-{n + 1:02d}": f"w{n}" for n in range(9)}
    first = tiny.run(f"word if word in {[inputs[i] for i in known[:3] + held]} else ''")
    fits = tiny.run(f"word if word in {[inputs[i] for i in known]} else ''")
    return "Baseline" in first and "Undo: the held-back cases got worse" in fits and "Known cases      6 of 6" in fits


def stops_after_no_gain(tmp):
    """Three rounds with no gain: stop, and a person decides."""
    tiny = Tiny(tmp, words(9))
    said = [tiny.run("word if word < 'w4' else ''", f"n/a: {n}") for n in range(4)]
    return all("Undo: no gain" in s for s in said[1:]) and "Stop. 3 rounds" in said[3] and "Stop." not in said[2]


def outputs_change(tmp):
    """With --times 3, a case that fails once in a while is a fail, and the note says how often."""
    tiny = Tiny(tmp, words(3))
    count = tiny.feature / "count"
    count.write_text("")
    tiny.run(f"(open({str(count)!r}, 'a').write(word + ' '), word if open({str(count)!r}).read().split().count(word) != 2 else 'x')[1]", "n/a", "--times", "3")
    results = (tiny.feature / "test-set" / "results-0.csv").read_text()
    return results.count("failed 1 of 3 times") == 2


def person_beats_agent(tmp):
    """The agent marks first, a person's mark wins, the log says how often they agree, and a mark stays while the output stays."""
    tiny = Tiny(tmp, words(9, "judge"))
    everything = tiny.ids(False) + tiny.ids(True)
    waits = tiny.run("word")
    agent = tiny.mark({i: "pass" for i in everything}, "agent")
    person = tiny.mark({everything[0]: "fail", everything[1]: "pass"}, "Jana")
    late = tiny.mark({everything[0]: "pass"}, "agent")
    same = tiny.run("word", "n/a: 2")
    wrong = tiny.mark({"C-99": "pass", everything[0]: "almost"}, "Jana")
    return ("Open: 9 outputs to judge" in waits and "Known cases      6 of 6" in agent and "Known cases      5 of 6" in person
            and "Known cases      5 of 6" in late and "Known cases      5 of 6" in same and "Open" not in same
            and "2 (Jana). The agent gave the same mark on 1 of 2" in tiny.log() and "C-99 is not a case" in wrong and "almost" in wrong)


def page_for_people(tmp):
    """The page has every output that a person judges, no mark of the agent, and a text cannot end its script."""
    tiny = Tiny(tmp, [["a", "made up", f"</script>{n}", "judge", "It is short.", ""] for n in range(3)])
    tiny.run("word")
    tiny.mark({"C-01": "fail"}, "agent")
    text = Path(tool("page", tiny.feature).strip()).read_text(encoding="utf-8")
    data = json.loads(re.search(r"^const data = (.*);$", text, re.M).group(1).replace("<\\/", "</"))
    return len(data["outputs"]) == 3 and data["good"] == "it repeats the word" and text.count("</script>") == 1 and set(data["outputs"][0]) == {"case", "about", "input", "good", "output"}


def promptfoo_config(tmp):
    """Promptfoo gets the known cases only, and runs the command in the folder of the build."""
    tiny = Tiny(tmp, [*words(2, "contains"), ["b", "made up", "w2", "not", "no\nnever", ""]])
    tiny.run("word")
    said = tool("promptfoo", tiny.feature)
    config = json.loads((tiny.feature / "test-set" / "promptfooconfig.json").read_text())
    provider = config["providers"][0]
    return "npx promptfoo@latest eval" in said and len(config["tests"]) == 2 and Path(provider["config"]["basePath"]) == (tiny.feature / "build").resolve() and provider["id"].endswith("case.py")


def refuses_loose_changes(tmp):
    """A score belongs to one commit, so changes that nobody committed stop the round."""
    feature, repo, _ = replay(tmp)
    (repo / "README.md").write_text("changed\n")
    return "Stopped: Some changes are not committed." in tool("run", feature, repo, "--change", "x") and "| 4 |" not in (feature / "test-set" / "rounds.md").read_text()


CHECKS = [
    ("the sample gets better over three rounds, and one bad change is undone", sample_rounds),
    ("one case in three is held back, from every topic", splits_by_topic),
    ("a case that nobody can check is refused", refuses_bad_cases),
    ("a change that only fits the known cases is undone", held_back_wins),
    ("three rounds with no gain stop the work", stops_after_no_gain),
    ("a case that fails once in three runs is a fail", outputs_change),
    ("a person's mark wins over the agent's", person_beats_agent),
    ("the page for people shows every output and no mark", page_for_people),
    ("a Promptfoo config with the known cases", promptfoo_config),
    ("no score for changes that are not committed", refuses_loose_changes),
]


def run():
    results = []
    for name, check in CHECKS:
        with tempfile.TemporaryDirectory() as tmp:
            try:
                problem = None if check(Path(tmp).resolve()) else "wrong result"
            except Exception as exc:
                problem = repr(exc)
        results.append((f"rounds: {name}", problem))
    return results


if __name__ == "__main__":  # makes the log and the results of the sample again, after a change in the sample
    with tempfile.TemporaryDirectory() as tmp:
        feature, _, said = replay(Path(tmp).resolve())
        print("\n".join(said))
        (ENGINEER / "test-set" / "rounds.md").write_text(as_sample(feature), encoding="utf-8")
        for name in ("results-3.csv", "held-back/results-3.csv"):
            shutil.copy(feature / "test-set" / name, ENGINEER / "test-set" / name)
