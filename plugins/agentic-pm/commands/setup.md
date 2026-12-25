---
name: agentic-pm:setup
description: Let the agents use your company's own skills and plugins, and read your data (for example Datadog, Jira, Notion). Run it again to change the list.
allowed-tools: Read, Glob, Grep, Write, Edit, Bash, Skill
user-invocable: true
argument-hint: "[skill or connector names]"
---

# Setup

Fills in "Company skills" and "Data connectors" in `product/team-context.md`.

## Steps

1. **Load the rules.** Load the `operating-rules` skill.

2. **Open the file.** If `product/team-context.md` does not exist, create `product/` as `/agentic-pm:start` does, without its questions. If the two sections are missing, copy them from `${CLAUDE_PLUGIN_ROOT}/references/team-context.md`.

3. **Propose a list.** Look at your own list of skills, without the `agentic-pm:` ones, and at your connectors (the servers behind your `mcp__` tools). For each step, pick only what clearly fits, such as code style for `develop` or test rules and a security review for `qa`. Leave out skills that push, deploy or send messages. Show the list with a short reason for each. If nothing fits, say so and stop.

4. **Ask one question:** use this list, change it, or skip? If the user names a skill that you do not have, an agent cannot load it. Say how to fix that: install its plugin, or run `/add-dir <repository>` if it is in another repository. A skill with `disable-model-invocation: true` works only when a person runs it.

5. **Save** the exact names, for example `- qa: acme-qa:test-standards`. Separate two skills with a comma. For a connector, advise an account that can only read.

6. **Next step.** Show what you saved, and offer `/agentic-pm:start`.
