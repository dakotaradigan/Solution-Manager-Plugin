"""Checks that every agent can reach the skills it is told to follow.

A plugin agent with a `tools:` list can load skills only when that list
includes `Skill`. In 2.0.0 no agent had it, so no agent could load a skill.

Used by run_evals.py (reads the agent files) and by run_skill_evals.py (starts
each agent in a real Claude Code with a fake model).
"""

import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "plugins" / "agentic-pm" / "scripts"))
sys.path.insert(0, str(ROOT / "diagrams"))
import build_images  # noqa: E402
import check_handoffs as ch  # noqa: E402

# Every agent loads these two. The README picture says so once instead of on each step.
EVERY_AGENT = ["operating-rules", "handoff-artifacts"]
STEPS = {*ch.STEP_OF.values(), "qa"}
AGENT_OF = {"develop": "development-agent", "spec": "spec-design-agent"}


def front_matter(path):
    """Read the two shapes the agent files use: `key: value` and a `- item` list."""
    fields, key = {}, None
    for line in path.read_text().split("---\n", 2)[1].splitlines():
        if line.startswith("  - "):
            fields[key] = [*(fields[key] or []), line[4:].strip()]
        elif ":" in line:
            key, value = (part.strip() for part in line.split(":", 1))
            fields[key] = value
    return fields


def preloaded(agent_file):
    return front_matter(agent_file).get("skills") or []


def named_skills(agent_file, plugin):
    """The plugin skills that the agent's instructions mention, in order."""
    body = agent_file.read_text().split("---\n", 2)[2]
    known = {p.parent.name for p in Path(plugin).glob("skills/*/SKILL.md")}
    return [s for s in dict.fromkeys(re.findall(r"`([\w-]+)`", body)) if s in known]


def on_demand(agent_file, plugin):
    """The skills the agent loads itself, only when it needs them."""
    return [s for s in named_skills(agent_file, plugin) if s not in preloaded(agent_file)]


def check_agent_skills(plugin):
    """Every skill an agent names must exist and be reachable by that agent."""
    plugin, issues = Path(plugin), []
    known = {p.parent.name for p in plugin.glob("skills/*/SKILL.md")}
    reached = set()
    for path in sorted(plugin.glob("agents/*.md")):
        body = path.read_text().split("---\n", 2)[2]
        skills = preloaded(path)
        tools = front_matter(path).get("tools")
        named = named_skills(path, plugin)
        promised = re.search(r"Follow the (.+?) skills\. They are already in your context", body)
        for s in skills:
            if s not in known:
                issues.append(ch.Issue("UNKNOWN_SKILL", path.name, f"skills: names '{s}', which is not in skills/"))
        for s in re.findall(r"`([\w-]+)`", promised.group(1)) if promised else []:
            if s not in skills:
                issues.append(ch.Issue("SKILL_NOT_PRELOADED", path.name, f"The text says '{s}' is loaded, but skills: does not list it"))
        if tools and (named or skills) and "Skill" not in re.split(r",\s*", tools):
            issues.append(ch.Issue("SKILL_TOOL_MISSING", path.name, "tools: has no Skill, so this agent cannot load a skill"))
        if path.stem.endswith("-agent"):
            step = re.search(r"company skills that the team context lists for the step `([\w-]+)`", body)
            if step is None or step.group(1) not in STEPS or path.stem != AGENT_OF.get(step.group(1), f"{step.group(1)}-agent"):
                issues.append(ch.Issue("NO_COMPANY_SKILL_STEP", path.name, "The text does not say which step's company skills to load"))
        reached |= {*named, *skills}
    for s in sorted(known - reached):
        issues.append(ch.Issue("SKILL_UNUSED", s, "No agent names this skill, so nothing loads it"))
    return issues


def check_code_style(build_dir, start_dir):
    """Did a build follow the sample skill acme-code-style? Each new Python file names its owner in its docstring."""
    issues = []
    for path in sorted(Path(build_dir).rglob("*.py")):
        name = path.relative_to(build_dir)
        if (Path(start_dir) / name).exists():
            continue
        doc = ast.get_docstring(ast.parse(path.read_text())) or "-"
        if not doc.splitlines()[-1].startswith("Owner: "):
            issues.append(ch.Issue("COMPANY_SKILL_NOT_FOLLOWED", str(name), "The docstring does not end with 'Owner: <team>'."))
    return issues


def check_picture(plugin, steps=build_images.STEPS):
    """The README picture "steps and skills" must list the skills each agent really loads."""
    issues = []
    for _lane, _name, command, _what, always, _needed, _output in steps:
        path = Path(plugin) / "agents" / f"{AGENT_OF.get(command, f'{command}-agent')}.md"
        if path.exists() and preloaded(path) != EVERY_AGENT + always:
            issues.append(ch.Issue("PICTURE_OUTDATED", path.name, f"The picture shows {always}, the agent loads {preloaded(path)}"))
    return issues
