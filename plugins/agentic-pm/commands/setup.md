---
name: agentic-pm:setup
description: Choose which of your company's own skills, other plugins and data connectors (for example Datadog, Jira, Notion) the agents use, for each step. Run it again to change the list.
allowed-tools: Read, Glob, Grep, Write, Edit, Bash, Skill
user-invocable: true
argument-hint: "[skill or connector names]"
---

# Setup

Fills in "Company skills and connectors" in `product/team-context.md`.

## Steps

1. **Load the rules.** Load the `operating-rules` skill.

2. **Open the team context.** If `product/team-context.md` does not exist, create `product/` as `/agentic-pm:start` does in its first run, without its questions. If the file has no section "Company skills and connectors", add that section from `${CLAUDE_PLUGIN_ROOT}/references/team-context.md`.

3. **Find what is here.**
   - Skills: your own list of skills, without the `agentic-pm:` ones. An agent can load each skill in that list.
   - Connectors: the servers behind your `mcp__<server>__<tool>` tools.
   - If "Systems and code" names a repository outside this folder, look in its `.claude/skills/`. Skills there work only after `/add-dir <repository>`, in each session.

4. **Propose a table.** Use the names from the arguments if there are any. Else pick from the descriptions, at most two skills for a step, and only when one clearly fits:

   | Step | What helps |
   |------|------------|
   | `analytics`, `research` | A connector to read: metrics, tickets, notes. A research or data skill. |
   | `roadmap`, `prototype` | Planning rules, the design system. |
   | `spec` | API, data and architecture rules. |
   | `develop` | Code style and framework rules. |
   | `qa` | Test, accessibility and code review rules. |

   Leave out a skill that only pushes, merges, deploys or sends messages. Show the table with one short reason for each row. If nothing fits, say so, and say that a team skill is a file `.claude/skills/<name>/SKILL.md`.

5. **Let the user choose.** Ask two things: which rows to use, and which of them are required. Explain "required" in one line: the step stops when that skill or connector is not there. The default is `no`.

   If the user names a skill that is not in your list, it is not installed, or its author allows only a person to start it (`disable-model-invocation: true`). Say which of the two it is. Do not add it: an agent cannot load it.

6. **For a connector, say how to keep it safe.** Agentic-PM only reads from it. A read-only account makes sure of that. For Datadog, that is a role without the permission `mcp_write`.

7. **Save** the rows in `product/team-context.md`. Write each name exactly as in your list, for example `acme-code-style` or `acme-qa:test-standards`. Keep the rows that the user did not change.

8. **Show the result:** the table, and the file path. Then offer `/agentic-pm:start`.
