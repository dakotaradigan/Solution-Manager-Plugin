"""Runs roadmap.py on small projects made from the sample features. Used by run_evals.py."""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "plugins" / "agentic-pm" / "scripts" / "roadmap.py"
EXPECTED = ROOT / "evals" / "expected"
INTAKE = EXPECTED / "transition-intake"
CHECKLIST = ROOT / "evals" / "fixtures" / "onboarding-checklist"
FORM, STATUS, WASH = "Standard intake form with custodian file ingestion", "Request status tracking for RMs", "Automated household wash-sale check"


def make(product, *features, room=None, changes=""):
    """Put the features in a project, run the script, and return the roadmap and its rows: name to place."""
    for source in features:
        shutil.copytree(source, product / "features" / source.name, dirs_exist_ok=True)
    if room:
        (product / "team-context.md").write_text(f"## People in each lane\n\n- Features at the same time: {room}\n")
    if changes:
        (product / "roadmap.md").write_text(f"# Roadmap\n\nOld text.\n\n## Changes by the Product Lead\n\n{changes}\n")
    return again(product)


def again(product):
    out = subprocess.run([sys.executable, str(SCRIPT), str(product)], capture_output=True, text=True)
    if out.returncode:
        return out.stderr, {}
    text = (product / "roadmap.md").read_text(encoding="utf-8")
    cells = [line.split(" | ") for line in text.splitlines() if line.startswith("| ")][1:]
    return text, {c[1]: c[0].strip("| ") for c in cells}


def building(product, source=CHECKLIST, name="onboarding-checklist"):
    """The checklist feature, back at the step where engineers have it."""
    folder = product / "features" / name
    shutil.copytree(source, folder)
    answer = folder / "engineering-handoff.md"
    answer.write_text(answer.read_text().replace("Answer: MERGED", "Answer: PENDING"))
    return folder


def sample(product):
    """The sample in evals/expected/ is what the script makes today. Its changes are kept."""
    product.mkdir()
    shutil.copy(EXPECTED / "roadmap.md", product / "roadmap.md")
    text, _ = make(product, INTAKE, room=1)
    return text == (EXPECTED / "roadmap.md").read_text(encoding="utf-8")


def under_way(product):
    """A feature with the engineers is Now, also with the lowest score. Its other ideas compete. Room for 1 means nothing else starts."""
    folder = building(product)
    for name in ("outcome-contract.md", "option-assessment.md"):
        path = folder / name
        path.write_text(path.read_text().replace("| 0.78 |", "| 0.01 |"))
    _, rows = make(product, INTAKE, room=1)
    return rows["Onboarding checklist"] == "Now" and rows[FORM] == "Next" and rows["CSV import rewrite"] == "Later"


OLD_NUMBERS = "scored with the numbers from before the go-live"


def shipped(product):
    """What is live stays until someone checked its KPIs. It takes no place in Now, and the Product Lead cannot move it."""
    text, rows = make(product, CHECKLIST, INTAKE, room=1, changes="- Onboarding checklist: later. It was planned for spring.")
    return rows["Onboarding checklist"] == "Shipped" and "`onboarding-checklist`, check the KPIs on 2027-01-25" in text and rows[FORM] == "Now" and OLD_NUMBERS in text


def merged_not_on(product):
    make(product, CHECKLIST)
    answer = product / "features" / CHECKLIST.name / "engineering-handoff.md"
    answer.write_text(answer.read_text().replace("Live since: 2026-12-14", "Live since: pending"))
    text, rows = again(product)
    return rows["Onboarding checklist"] == "Shipped" and "users do not have it yet" in text and OLD_NUMBERS not in text


def short_path(product):
    """The Product Lead already decided to do it. It has no score, takes a place in Now, and can still be moved."""
    text, rows = make(product, EXPECTED / "invite-reminder", INTAKE, room=1)
    first = rows["Reminder for open invites"] == "Now" and rows[FORM] == "Next" and "44%, target 55% | - | - | `invite-reminder`, defined, short path" in text
    (product / "roadmap.md").write_text(text.replace("## Changes by the Product Lead\n", "## Changes by the Product Lead\n\n- Reminder for open invites: later. The form comes first.\n"))
    _, rows = again(product)
    return first and rows["Reminder for open invites"] == "Later" and rows[FORM] == "Now"


def checked(product):
    """After the result, the feature leaves the roadmap. The ideas that nobody picked stay."""
    text, rows = make(product, CHECKLIST, CHECKLIST.with_name("onboarding-checklist-2"), INTAKE, room=2)
    return "Onboarding checklist" not in rows and rows["Usage-based trial extension"] in ("Next", "Now") and "0.43 | `transition-intake`, defined" in text


def changes(product):
    """A change with a reason wins over the score, twice in a row. One without a reason, or for an unknown name, is reported."""
    lines = f"- {WASH}: next. The regulator asks about it.\n- {STATUS}: no. The new form shows the status.\n- Dark mode: now. I like it.\n- {FORM}: later"
    make(product, INTAKE, room=1, changes=lines)
    text, rows = again(product)
    return rows[WASH] == "Next" and rows[STATUS] == "Not doing" and rows[FORM] == "Now" and lines in text and text.count("has no effect") == 2


def too_many(product):
    building(product)
    text, rows = make(product, INTAKE, room=1, changes=f"- {FORM}: now. Two customers wait for it.")
    return rows[FORM] == "Now" and "2 features are in Now, and the team has room for 1" in text


def close_call(product):
    text, _ = make(product, CHECKLIST, INTAKE, room=1)
    return f"Close call: {STATUS} (0.25) and Usage-based trial extension (0.23)" in text


def draft(product):
    """A score that nobody confirmed is not on the roadmap."""
    make(product, INTAKE)
    contract = product / "features" / INTAKE.name / "outcome-contract.md"
    contract.write_text(contract.read_text().replace("status: handed-off", "status: draft"))
    text, rows = again(product)
    return not rows and "No confirmed score yet: `transition-intake`" in text and "not set in `team-context.md`" in text


def old_score(product):
    """A score from before Reach has no share of users in it, so it looks better than it is."""
    make(product, INTAKE)
    for name in ("outcome-contract.md", "option-assessment.md"):
        path = product / "features" / INTAKE.name / name
        path.write_text(path.read_text().replace("| Reach |", "| Audience |"))
    text, _ = again(product)
    return "do not count reach, so they look too high: `transition-intake`" in text


def no_project(product):
    text, _ = again(product)
    return "/agentic-pm:start" in text and not product.exists()


CASES = [
    ("the sample roadmap is up to date", sample),
    ("a feature that is being built stays in Now", under_way),
    ("a shipped feature stays until its KPIs are checked", shipped),
    ("a merged feature that users do not have yet", merged_not_on),
    ("a feature on the short path is in Now until someone moves it", short_path),
    ("a checked feature leaves the roadmap, its other ideas stay", checked),
    ("the Product Lead's changes win and stay", changes),
    ("more features in Now than the team can build", too_many),
    ("a close call between Next and Later", close_call),
    ("a score that nobody confirmed", draft),
    ("a score from before Reach", old_score),
    ("no project yet", no_project),
]


def run():
    results = []
    for name, case in CASES:
        with tempfile.TemporaryDirectory() as tmp:
            try:
                problem = None if case(Path(tmp) / "product") else "wrong roadmap"
            except Exception as exc:
                problem = repr(exc)
        results.append((f"roadmap: {name}", problem))
    return results
