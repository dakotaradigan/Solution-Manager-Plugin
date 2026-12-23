# Contributing to Agentic-PM

This file is for people and agents working on the plugin source. Claude Code does not load it at runtime.

- The runtime rules live in `skills/operating-rules/SKILL.md`. Every command loads that skill first. Change rules there, not here.
- Plugin name: `agentic-pm`. Commands are `/agentic-pm:<command>`.

## Layout

```
.claude-plugin/plugin.json
commands/            start, status, help, research, roadmap, prototype, spec, gate-a, develop, qa,
                     analytics, gate-b
agents/              the 7 lane agents; workers theme-extractor,
                     evidence-gap-check, perspective-reviewer
skills/
  operating-rules/         lanes, chain, gates, hard rules (load first)
  handoff-artifacts/       the chain and its file rules
  prioritization-scoring/  cost / time to market / value
  research-synthesis/      source types, IDs, confidence
  market-sizing/ win-loss-analysis/ codebase-discovery/
  design-decisions/        option tradeoffs and decision records
  requirements-generator/ nfr-definition/ canonical-data/ api-contracts/
  event-integration/ migration-path/ operating-model/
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

After changing an agent or a skill, run `python3 evals/run_skill_evals.py`. It starts each agent in the real Claude Code with a fake model and checks that its skills arrive. It needs the `claude` CLI, but no sign-in.

An agent that uses a skill needs `Skill` in its `tools:` line. List the skills it always needs under `skills:`, so that they are in its context from the start. Name the others in its instructions.

After changing an agent, also run `python3 evals/run_agent_evals.py` with a signed-in `claude`. It runs the agents live on `sample-data/research` and grades their output. It uses model calls, so it is not in CI.

## Versioning

On every release: bump `.claude-plugin/plugin.json` and the entry in the root `.claude-plugin/marketplace.json`, and add a `CHANGELOG.md` entry.
