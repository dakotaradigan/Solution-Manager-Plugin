# Agentic-PM: notes for contributors

Claude Code does not load this file when the plugin is installed. It is for people and agents working on the plugin source.

- The runtime rules live in `skills/operating-rules/SKILL.md`. Every command loads that skill first. Change rules there, not here.
- Plugin name: `agentic-pm`. Commands are `/agentic-pm:<command>`.

## Layout

```
.claude-plugin/plugin.json
commands/            start, status, help (more per phase)
agents/              the 7 agents (from phase 2)
skills/
  operating-rules/         lanes, chain, gates, hard rules (load first)
  handoff-artifacts/       the chain and its file rules
  prioritization-scoring/  cost / time to market / value
references/
  handoffs/                7 handoff templates
  gates.md
  funnel-state-template.md
  team-context.md
  domain-knowledge-base.md generic checklists
scripts/check_handoffs.py  handoff checker (stdlib Python)
```

## Evals

Run `python3 evals/run_evals.py` from the repository root before every PR. CI runs it too. When you change a rule, add an eval case that proves the checker enforces it.

## Versioning

On every release: bump `.claude-plugin/plugin.json` and the entry in the root `.claude-plugin/marketplace.json`, and add a `CHANGELOG.md` entry.
