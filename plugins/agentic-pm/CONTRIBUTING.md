# Contributing to Agentic-PM

This file is for people and agents working on the plugin source. Claude Code does not load it at runtime.

- The runtime rules live in `skills/operating-rules/SKILL.md`. Every command loads that skill first. Change rules there, not here.
- Plugin name: `agentic-pm`. Commands are `/agentic-pm:<command>`.

## Layout

```
.claude-plugin/plugin.json
commands/            start, setup, status, help, research, roadmap, prototype, spec, gate-a, develop, qa,
                     gate-b, handoff, analytics
agents/              the 7 lane agents; workers theme-extractor,
                     evidence-gap-check, perspective-reviewer
skills/
  operating-rules/         lanes, chain, gates, hard rules (load first)
  handoff-artifacts/       the chain and its file rules
  prioritization-scoring/  cost / time to market / value
  research-synthesis/      source types, IDs, confidence
  user-research/           interview guide, test plan, notes
  competitor-research/     the company and its market first, then its competitors
  market-sizing/ win-loss-analysis/ codebase-discovery/
  design-decisions/        option tradeoffs and decision records
  test-set/                cases, judging, rounds, and other eval tools
  production-checks/       the list of checks (the script reads it) and how to prove them
  requirements-generator/ nfr-definition/ canonical-data/ api-contracts/
  event-integration/ migration-path/ operating-model/
references/
  handoffs/                handoff templates, and the PR text
  review-page.html         the page where a person reads the outputs of a test set
  gates.md
  funnel-state-template.md
  team-context.md
  domain-knowledge-base.md generic checklists
hooks/hooks.json           stops our agents and their helpers from pushing, merging, deploying or deciding a gate, and hides the held-back cases
scripts/                   Python, standard library only
  check_handoffs.py        handoff checker, and the only place that says what comes next
  content_rules.py         what the product files must say: inputs, proofs, scores, testable stories, rollout
  sources.py               text copies of Office, PDF and web pages, and what nobody can read
  facts.py                 one number from a CSV file, for a proof
  test_set.py              the cases, the rounds, and keep or undo
  production_checks.py     the checks that a script can do, and the score
  new_round.py             keeps the last round's files as a record
  pack_handoff.py          packs the verified branch for engineers
  block_push.py            the hook
  kpi_window.py            before and now numbers from a CSV, with a range
  how_long.py              how long a rollout must run, before the numbers can answer
  roadmap.py               now, next and later for all features
```

## Evals

Run `python3 evals/run_evals.py` from the repository root before every PR. CI runs it too. When you change a rule, add an eval case that proves the checker enforces it. After a change in the sample build or its cases, run `python3 evals/round_checks.py` to make its log again.

After changing an agent, a skill or the hook, run `python3 evals/run_skill_evals.py`. It starts each agent in the real Claude Code with a fake model. It checks that its skills arrive, that it cannot push, and that the development agent cannot see the held-back cases. It needs the `claude` CLI, but no sign-in.

An agent that uses a skill needs `Skill` in its `tools:` line. List the skills it always needs under `skills:`, so that they are in its context from the start. Name the others in its instructions.

After changing an agent, also run `python3 evals/run_agent_evals.py` with a signed-in `claude`. It runs the agents live on `sample-data/research` and grades their output. It uses model calls, so it is not in CI.

## Versioning

On every release: bump `.claude-plugin/plugin.json` and the entry in the root `.claude-plugin/marketplace.json`, and add a `CHANGELOG.md` entry.
