"""Checks that a first-time user is never sent to a dead end.

Used by run_evals.py. Each check guards against a fault that 2.0.0 or 2.0.1 had,
or against docs that drift from the commands.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "plugins" / "agentic-pm" / "scripts"))
import check_handoffs as ch  # noqa: E402

COMMAND = re.compile(r"/agentic-pm:([a-z-]+)")
# A subagent cannot ask a person anything, so its instructions must not tell it to.
ASKS_A_PERSON = re.compile(r"\bask (?:them|the user|the Product Lead|the Architect|the Engineer)\b|\bConfirm with\b", re.I)


def check_ux(plugin):
    plugin, issues = Path(plugin), []
    commands = {p.stem for p in plugin.glob("commands/*.md")}

    # /help and the README table list every command, and only commands that exist.
    for path, needed in ((plugin / "commands" / "help.md", commands - {"help"}), (plugin / "README.md", commands)):
        listed = set(COMMAND.findall(path.read_text(encoding="utf-8")))
        for name in sorted(needed - listed):
            issues.append(ch.Issue("COMMAND_NOT_LISTED", path.name, f"/agentic-pm:{name} is missing."))
        for name in sorted(listed - commands):
            issues.append(ch.Issue("UNKNOWN_COMMAND", path.name, f"/agentic-pm:{name} does not exist."))

    # Every next step names a command that exists, or says what a person does.
    for key, (_stage, _who, step) in ch.NEXT_STEP.items():
        for name in COMMAND.findall(step):
            if name not in commands:
                issues.append(ch.Issue("UNKNOWN_COMMAND", "check_handoffs.py", f"{key}: /agentic-pm:{name} does not exist."))

    # The slash menu shows the commands, not the knowledge that agents load.
    for path in sorted(plugin.glob("skills/*/SKILL.md")):
        head = path.read_text(encoding="utf-8").split("---\n", 2)[1]
        if "user-invocable: false" not in head:
            issues.append(ch.Issue("SKILL_IN_MENU", path.parent.name, "Add 'user-invocable: false' to keep it out of the slash menu."))

    for path in sorted(plugin.glob("agents/*.md")):
        found = ASKS_A_PERSON.search(path.read_text(encoding="utf-8").split("---\n", 2)[2])
        if found:
            issues.append(ch.Issue("AGENT_ASKS_PERSON", path.name, f"'{found.group(0)}': an agent cannot ask a person. Ask in the command."))

    version = json.loads((plugin / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    for path, words in ((plugin / "commands" / "help.md", f"Agentic-PM {version}"), (plugin / "README.md", f"Version {version}."),
                        (plugin / "CHANGELOG.md", f"## {version} ")):
        if words not in path.read_text(encoding="utf-8"):
            issues.append(ch.Issue("VERSION_MISMATCH", path.name, f"plugin.json says {version}, but '{words}' is not here."))
    return issues
