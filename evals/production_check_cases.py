"""Runs production_checks.py on the sample build, clean and with planted faults. Used by run_evals.py."""

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import round_checks as rounds

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "plugins" / "agentic-pm" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import check_handoffs as ch  # noqa: E402

ENGINEER = rounds.ENGINEER
FILE = "production-checks.md"
NO_COMMIT = "n/a: reference build"
KEY = "AKIA" + "Q3EGR5BX7LMN2PWT"  # not a real key. In two parts, so that no scanner stops at this file


def script(name, *args):
    done = subprocess.run([sys.executable, str(SCRIPTS / name), *map(str, args)], capture_output=True, text=True)
    return done.stdout + done.stderr


def build(tmp, plant=None):
    """The sample feature after QA, and its build on a branch of the sample app. plant(repo) adds a fault to the build."""
    feature, repo = tmp / "product" / "features" / "transition-intake", tmp / "app"
    (tmp / "sample-data").symlink_to(ROOT / "sample-data")  # the sample names its sources there
    shutil.copytree(rounds.SAMPLE, feature, ignore=shutil.ignore_patterns("engineer"))
    for name in ("gate-a-decision.md", "delivery-evidence.md", FILE):
        shutil.copy(ENGINEER / name, feature)
    shutil.copytree(ENGINEER / "test-set", feature / "test-set")
    no_cache = shutil.ignore_patterns("__pycache__")
    shutil.copytree(ROOT / "sample-data" / "intake-app", repo, ignore=no_cache)
    rounds.git(repo, "init", "-q", "-b", "main")
    rounds.git(repo, "add", "-A")
    rounds.git(repo, "commit", "-qm", "Sample app")
    rounds.git(repo, "checkout", "-qb", "agentic-pm/transition-intake")
    shutil.copytree(ENGINEER / "intake-app", repo, dirs_exist_ok=True, ignore=no_cache)
    if plant:
        plant(repo)
    rounds.git(repo, "add", "-A")
    rounds.git(repo, "commit", "-qm", "S-1 to S-3")
    head = rounds.git(repo, "rev-parse", "HEAD")
    for name in ("delivery-evidence.md", FILE, "test-set/rounds.md"):
        path = feature / name
        path.write_text(path.read_text(encoding="utf-8").replace(NO_COMMIT, head), encoding="utf-8")
    return feature, repo


def codes(feature):
    return {issue.code for issue in ch.check_feature(feature)}


def rows(feature):
    return dict(re.findall(r"^\| ([A-Z]+-\d+) .*? \| (pass|open|n/a) \|", (feature / FILE).read_text(encoding="utf-8"), re.M))


def add_to(repo, file, text):
    with (repo / file).open("a", encoding="utf-8") as f:
        f.write(text)


def sample(tmp):
    """The sample's own file is what the script makes today, and READY passes with two checks open for a person."""
    feature, repo = build(tmp)
    before = (feature / FILE).read_text(encoding="utf-8")
    said = script("production_checks.py", feature, repo)
    return (feature / FILE).read_text(encoding="utf-8") == before and said.startswith("14 of 16 checks pass (87%)") and said.count("(Engineer)") == 2 and not codes(feature)


def planted_key(tmp):
    """A key in the code stays open, lowers the score, stops READY, and stops the handoff. The key itself is written nowhere."""
    feature, repo = build(tmp, lambda repo: add_to(repo, "intake/notify.py", f'\nMAIL_KEY = "{KEY}"\n'))
    said = script("production_checks.py", feature, repo)
    text = (feature / FILE).read_text(encoding="utf-8")
    (feature / FILE).write_text(text.replace("| open | AWS key", "| pass | AWS key"), encoding="utf-8")  # an agent that hides it
    again = script("production_checks.py", feature, repo)
    gate = (rounds.ROOT / "evals" / "fixtures" / "onboarding-checklist" / "gate-b-decision.md").read_text(encoding="utf-8")
    refused = codes(feature)
    (feature / "gate-b-decision.md").write_text(gate.replace("onboarding-checklist", feature.name), encoding="utf-8")
    packed = script("pack_handoff.py", feature, repo)
    return (said == again and said.startswith("13 of 16 checks pass (81%)") and "AWS key in intake/notify.py:" in said and KEY not in text + said + packed
            and "OPEN_FOR_AGENT" in refused and "Not ready: There is a AWS key" in packed and not (feature / "handoff" / f"{feature.name}.bundle").exists())


def other_faults(tmp):
    """A password, debug output and a new package are open. Made-up values and old code are not."""
    def plant(repo):
        add_to(repo, "intake/notify.py", 'DB = "postgres://admin:Sommer2026@db.internal/app"\nOLD = {"password": "fake-password-1"}\nprint(f"token={OLD}")  # TODO remove\n')
        (repo / "requirements.txt").write_text("requests==2.0.0\n")
    feature, repo = build(tmp, plant)
    said = script("production_checks.py", feature, repo)
    old = re.sub(r"^\| SEC-2 .*\n", "", (feature / FILE).read_text(encoding="utf-8"), flags=re.M)
    (feature / FILE).write_text(old, encoding="utf-8")
    said_new = script("production_checks.py", feature, repo)
    return "SEC-1" in said and "password in a link in intake/notify.py:" in said and "and" not in said.partition("SEC-1")[2].partition(".")[0] and "REL-3" in said and "SEC-2" in said_new and "Nobody checked this yet" in said_new


def another_commit(tmp):
    """After a new commit, what QA said about the old one does not count."""
    feature, repo = build(tmp)
    rounds.git(repo, "commit", "-q", "--allow-empty", "-m", "One more change")
    evidence = feature / "delivery-evidence.md"
    evidence.write_text(re.sub(r"- Commit: \w+", f"- Commit: {rounds.git(repo, 'rev-parse', 'HEAD')}", evidence.read_text(encoding="utf-8")), encoding="utf-8")
    stale = "CHECKS_OF_OTHER_BUILD" in codes(feature)
    script("production_checks.py", feature, repo)
    now = rows(feature)
    return stale and now["SEC-1"] == "pass" and now["SEC-4"] == now["OPS-1"] == "open" and "OPEN_FOR_AGENT" in codes(feature)


def made_up_test(tmp):
    """A pass that names a test which does not exist becomes open. A check that the company added stays."""
    feature, repo = build(tmp)
    path = feature / FILE
    text = path.read_text(encoding="utf-8").replace("test_sec_broken_file_does_not_stop_the_upload", "test_sec_nobody_wrote_this")
    path.write_text(text.replace("| REL-1 |", "| ACME-1 | Security | The security team saw the design | open | Meeting on Monday | Architect |\n| REL-1 |", 1), encoding="utf-8")
    said = script("production_checks.py", feature, repo)
    return "test_sec_nobody_wrote_this is not in the build" in said and "ACME-1" in said and said.startswith("13 of 17")


def no_repository(tmp):
    """A document has no code to scan. The first file has every check that nobody did as open."""
    feature, _ = build(tmp)
    (feature / FILE).unlink()
    evidence = feature / "delivery-evidence.md"
    evidence.write_text(re.sub(r"- Branch: .*", "- Branch: n/a: no repository", evidence.read_text(encoding="utf-8")), encoding="utf-8")
    script("production_checks.py", feature)
    now = rows(feature)
    return now["SEC-1"] == "n/a" and now["FUN-1"] == "pass" and now["SEC-3"] == "open" and {"OPEN_FOR_AGENT", "NO_PROBLEM_GUIDE"} <= codes(feature)


CASES = [
    ("the sample build: 14 of 16, and two checks wait for an engineer", sample),
    ("a planted key stays open, lowers the score and stops the handoff", planted_key),
    ("a password, debug output and a new package are found, made-up values are not", other_faults),
    ("a new commit starts the checks again", another_commit),
    ("a proof that does not exist is not a proof", made_up_test),
    ("a build with no repository", no_repository),
]


def run():
    results = []
    for name, case in CASES:
        with tempfile.TemporaryDirectory() as tmp:
            try:
                problem = None if case(Path(tmp).resolve()) else "wrong result"
            except Exception as exc:
                problem = repr(exc)
        results.append((f"production: {name}", problem))
    return results
