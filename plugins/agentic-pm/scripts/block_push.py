#!/usr/bin/env python3
"""Claude Code hook: stop Agentic-PM agents from pushing, merging, deploying or deciding a gate.

It also keeps the held-back test cases away from the development agent.

Claude Code runs this before every shell command and file change (hooks/hooks.json).
It blocks a call only when one of this plugin's agents makes it, or a helper that such
an agent started. What a person or the main session does is never touched.

It knows the usual push, merge, publish and deploy commands. It cannot know
every script, so do not give the agents production passwords or keys.

Try a command:  python3 block_push.py --test "git push origin main"
"""

import json
import os
import re
import shlex
import sys
import tempfile
from pathlib import Path

REASON = ("Agentic-PM agents never push, merge or deploy ({found}). "
          "Leave the work on the local branch. An engineer pushes it after Gate B.")
GATE_REASON = ("Agentic-PM agents never write {found}. They can read it, and rename it to keep it as a record. "
               "The command writes it after a person answers.")
HELD_REASON = ("The development agent never sees the held-back test cases ({found}). They show if a change really helps. "
               "Work with test-set/cases.csv and the newest test-set/results-<n>.csv.")
GATE_FILE = re.compile(r"(gate-[ab]-decision|engineering-handoff)[\w*-]*\.md\b")
GATE_READERS = {"cat", "head", "tail", "grep", "ls", "test", "[", "diff", "wc"}

# Words before the real command, such as `sudo git push`.
WRAPPERS = {"sudo", "env", "time", "nohup", "command", "exec", "xargs", "nice", "then", "do", "else", "if", "while", "!", "{"}
SHELLS = {"sh", "bash", "zsh", "dash", "eval"}
INTERPRETERS = {"python", "python3", "node", "ruby", "perl", "deno", "bun"}
GIT_OPTIONS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}
# gh and glab: anything that is not on this list can change the remote.
FORGE_READS = {"view", "list", "status", "diff", "checks", "checkout", "clone", "download", "watch", "search"}
BLOCKED_WORDS = {
    "kubectl": {"apply", "create", "delete", "edit", "patch", "replace", "rollout", "run", "scale", "set"},
    "helm": {"install", "uninstall", "upgrade", "rollback"},
    "terraform": {"apply", "destroy"}, "tofu": {"apply", "destroy"}, "terragrunt": {"apply", "destroy"},
    "pulumi": {"up", "destroy"},
    "docker": {"push"}, "podman": {"push"}, "gem": {"push"}, "twine": {"upload"}, "railway": {"up"},
}
for tool in ("npm", "pnpm", "yarn", "bun", "cargo", "poetry", "uv", "flit", "hatch", "pdm", "wrangler"):
    BLOCKED_WORDS[tool] = {"publish"}
# Tools that take `deploy`, `deploy:prod` or `deploy-prod` as a word.
DEPLOYERS = {"npm", "npx", "pnpm", "yarn", "bun", "bunx", "make", "just", "task", "rake", "vercel", "netlify", "fly", "flyctl",
             "firebase", "wrangler", "serverless", "sls", "cdk", "sam", "gcloud", "aws", "az", "railway", "eb", "cap",
             "gradle", "gradlew", "mvn"}


def split_commands(text):
    """Split a shell line into simple commands, each a list of words."""
    # Text in a heredoc is data, not a command, unless a shell reads it.
    text = re.sub(r"(?m)^(?!.*\b(?:ba|z|da)?sh\b)(.*)<<-?\s*(['\"]?)(\w+)\2(.*)\n(?:.*\n)*?\s*\3\s*$", r"\1\4", text)
    lexer = shlex.shlex(text.replace("\\\n", " "), posix=True, punctuation_chars=";&|()\n")
    lexer.whitespace, lexer.whitespace_split, lexer.commenters = " \t\r", True, "#"
    try:
        words = list(lexer)
    except ValueError:  # an open quote: read it as plain words
        words = text.split()
    commands, current = [], []
    for word in words:
        if word and set(word) <= set(";&|()\n"):
            commands.append(current)
            current = []
        else:
            current.append(word)
    return [c for c in [*commands, current] if c]


def find_blocked(text):
    """Return the part of a shell command that pushes, merges or deploys, or None."""
    for words in split_commands(text):
        for word in words:  # `$(...)` or backticks inside quotes
            for inner in re.findall(r"\$\((.+)\)|`(.+?)`", word, re.S):
                found = find_blocked("".join(inner))
                if found:
                    return found
        while words and (words[0] in WRAPPERS or re.match(r"\w+=", words[0])):
            words = words[1:]
        if not words:
            continue
        tool, args = os.path.basename(words[0]), words[1:]
        if tool in SHELLS:
            found = find_blocked(" ".join(args if tool == "eval" else [a for a in args if " " in a]))
            if found:
                return found
        if tool in SHELLS | INTERPRETERS:  # the script it runs
            script = next((os.path.basename(a) for a in args if not a.startswith("-")), "")
            tool = script if "." in script else tool
        plain = [a for a in args if not a.startswith("-")]
        if tool == "git":
            while args and args[0].startswith("-"):
                args = args[2:] if args[0] in GIT_OPTIONS_WITH_VALUE else args[1:]
            if args and args[0] in ("push", "send-pack"):
                return f"git {args[0]}"
        elif tool in ("gh", "glab"):
            if plain[:1] == ["api"]:
                method = re.search(r"(?:-X|--method)[ =]?(\w+)", " ".join(args))
                sends = any(re.match(r"-[fF]|--(raw-)?field|--input", a) for a in args)
                if (method and method.group(1).upper() != "GET") or (sends and not method):
                    return f"{tool} api, a write"
            elif len(plain) > 1 and not FORGE_READS & set(plain[:2]):
                return " ".join([tool, *plain[:2]])
        elif BLOCKED_WORDS.get(tool, set()) & set(plain[:3]):
            return " ".join([tool, *plain[:2]])
        elif tool in DEPLOYERS and any(re.match(r"deploy(ment)?\b", a) for a in plain):
            return f"{tool} deploy"
        elif tool == "vercel" and (not plain or "--prod" in args):
            return "vercel"
        elif re.fullmatch(r"(deploy|publish|release)[\w-]*\.(sh|py|js|ts)|deploy", tool):
            return tool
    return None


def find_gate_write(tool, call):
    """Return the gate file that a call would write, or None. Reading it, and `mv` to a name such as gate-a-decision-1.md, are fine."""
    if tool != "Bash":
        name = os.path.basename(call.get("file_path", ""))
        return name if GATE_FILE.fullmatch(name) else None
    command = call.get("command", "")
    redirect = re.search(r">[^\s;|&]*\s*[^\s;|&]*" + GATE_FILE.pattern, command)
    if redirect:
        return redirect.group(1) + ".md"
    for words in split_commands(command):
        named = [w for w in words if GATE_FILE.search(w)]
        words = [w for w in words if w not in WRAPPERS]
        archives = words[0] == "mv" and not re.search(r"(decision|handoff)\.md$", words[-1])
        reads = words[0] in GATE_READERS or [os.path.basename(w) for w in words[1:2]] == ["sources.py"]
        if named and not archives and not reads:
            return GATE_FILE.search(named[0]).group(0)
    return None


def find_held_back(event):
    """Return the place that development-agent wants to look at, when it holds the held-back cases of a test set."""
    if event.get("agent_type") != "agentic-pm:development-agent":
        return None
    call = event.get("tool_input", {})
    places = [str(call.get(name, "")) for name in ("command", "file_path", "path", "pattern", "glob")]
    return next((p for p in places if re.search(r"test-set\S*/held-back|held-back/", p)), None)


def is_ours(event):
    """True for one of our agents, and for a helper that one of them started.

    A company skill with `context: fork` runs in a helper with another agent type, and no event
    names its parent. So while a Skill or Agent call of ours is open, each helper that starts
    counts as ours. The notes are empty files in a temporary folder for the session.
    """
    notes = Path(tempfile.gettempdir()) / f"agentic-pm-{event.get('session_id')}"
    agent = notes / f"agent-{event.get('agent_id')}"
    ours = str(event.get("agent_type", "")).startswith("agentic-pm:") or agent.exists()
    kind, call = event.get("hook_event_name"), notes / f"call-{event.get('tool_use_id')}"
    if kind == "SubagentStart" and any(notes.glob("call-*")):
        agent.touch()
    elif kind == "PreToolUse" and ours and event.get("tool_name") in ("Skill", "Agent"):
        notes.mkdir(mode=0o700, exist_ok=True)
        call.touch()
    elif kind in ("PostToolUse", "PostToolUseFailure"):
        call.unlink(missing_ok=True)
    return ours


def main(argv):
    if argv[:1] == ["--test"]:
        found = find_blocked(" ".join(argv[1:])) or find_gate_write("Bash", {"command": " ".join(argv[1:])})
        print(f"blocked: {found}" if found else "allowed")
        return 0
    event = json.load(sys.stdin)
    tool, call = event.get("tool_name"), event.get("tool_input", {})
    if not is_ours(event) or tool in ("Skill", "Agent") or event.get("hook_event_name") != "PreToolUse":
        return 0
    reason = HELD_REASON
    try:
        found = find_held_back(event)
        if not found and tool in ("Bash", "Write", "Edit"):
            found, reason = find_gate_write(tool, call), GATE_REASON
        if not found and tool == "Bash":
            found, reason = find_blocked(call.get("command", "")), REASON
    except Exception as exc:  # when in doubt, stop
        found = f"unreadable command, {type(exc).__name__}"
    if found:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason.format(found=found),
        }}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
