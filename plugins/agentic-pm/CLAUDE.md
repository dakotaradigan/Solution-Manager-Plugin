# Agentic-PM

Agentic product management for any domain. Agents handle the research and the backlog. The team decides what to build.

Plugin name: `agentic-pm`. Commands are `/agentic-pm:<command>`.

## Model

- **3 lanes**, one per human who decides: Product Lead, Architect, Engineer.
- **7 agents**, each in the lane of the person who decides its output: research, roadmap, prototype, analytics (Product Lead); spec-design (Architect); development, qa (Engineer).
- **Handoff files** join the agents: Evidence Pack → Outcome Contract → Option Assessment → Gate A decision → Product Slice → Delivery evidence → Gate B review. Templates: `references/handoffs/`.
- **2 human gates**: Gate A before any build work, Gate B after release. See `references/gates.md`.
- **Scoring**: cost, time to market, value. See the `prioritization-scoring` skill.

## Rules

1. Agents pass work only through handoff files, never through chat.
2. Each agent states the one thing it decides.
3. An agent starts only when its upstream file exists.
4. No spec or build work before `gate-a-decision.md` says `Decision: GO`.
5. Agents never write a gate decision, never merge, and never deploy. Humans do.
6. Everything traces: stories to KPIs and evidence, QA results to stories, Gate B results to KPIs.
7. After writing a handoff, run `scripts/check_handoffs.py` on the feature folder and fix every issue.
8. Domain-neutral core. Domain and team details come from `references/team-context.md` (or `product/team-context.md` in the user's project).
9. Skills hold knowledge. Commands and agents hold workflow.
10. NFRs use the format Quality + Target + Conditions + Measurement.

## Layout

```
.claude-plugin/plugin.json
commands/            start, status, help (more per phase)
agents/              the 7 agents (from phase 2)
skills/
  handoff-artifacts/       the chain and its rules
  prioritization-scoring/  cost / time to market / value
references/
  handoffs/                7 handoff templates
  gates.md
  funnel-state-template.md
  team-context.md
  domain-knowledge-base.md generic checklists
scripts/check_handoffs.py  handoff checker (stdlib Python)
```

User project layout:

```
product/funnel.md
product/team-context.md
product/features/<feature-slug>/<handoff files>
```

## Evals

`python3 evals/run_evals.py` from the repository root. It lints templates, checks a golden fixture, and confirms the checker catches each kind of break. Run it before every PR. CI runs it too.

## Versioning

On every change: bump `.claude-plugin/plugin.json`, the entry in the root `.claude-plugin/marketplace.json`, and add a `CHANGELOG.md` entry.
