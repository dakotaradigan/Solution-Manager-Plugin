#!/usr/bin/env python3
"""Keep the last round as a record, so that the next round can write new files.

    python3 new_round.py product/features/<feature-slug> [--recheck]

Run it after the rework is done and before the new delivery-evidence.md. It works
after a QA HOLD, a Gate B ANOTHER-ROUND or engineers' CHANGES. It renames
delivery-evidence.md, production-checks.md, gate-b-decision.md, engineering-handoff.md
and handoff/ to the same free number, for example delivery-evidence-1.md. It deletes nothing.

--recheck is for a branch that changed after QA said READY. It keeps the old files
in the same way, and writes a delivery-evidence.md that waits for QA again.
"""

import re
import sys
from pathlib import Path

import check_handoffs as ch

FILES = ["delivery-evidence.md", "production-checks.md", "gate-b-decision.md", "engineering-handoff.md", "handoff"]


def archived(feature, name, n):
    stem, dot, ext = name.partition(".")
    return feature / f"{stem}-{n}{dot}{ext}"


def main(argv):
    recheck = "--recheck" in argv
    argv = [a for a in argv if a != "--recheck"]
    if len(argv) != 1 or argv[0].startswith("-"):
        print(__doc__.strip())
        return 2
    feature = Path(argv[0])
    state = ch.feature_stage(feature)
    allowed = ("READY", "HAND-OFF", "PENDING") if recheck else ("HOLD", "ANOTHER-ROUND", "CHANGES")
    evidence = ch.read(feature / "delivery-evidence.md") if (feature / "delivery-evidence.md").exists() else ""
    if state["decision"] not in allowed or (recheck and ch.decision_value(evidence, "Verdict") != "READY"):
        print(f"No new round: the last file is {state['last_file']} ({state['decision']}). Next: {state['next_step']}", file=sys.stderr)
        return 1
    n = 1
    while any(archived(feature, name, n).exists() for name in FILES):
        n += 1
    for name in FILES:
        if (feature / name).exists():
            new = archived(feature, name, n)
            (feature / name).rename(new)
            print(f"{name} -> {new.name}")
    if recheck:
        evidence = re.sub(r"^Verdict: READY$", "Verdict: PENDING", evidence, flags=re.M)
        (feature / "delivery-evidence.md").write_text(re.sub(r"\| pass \|", "| pending |", evidence), encoding="utf-8")
        print("delivery-evidence.md waits for QA")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
