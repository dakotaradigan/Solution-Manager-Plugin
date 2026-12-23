---
name: handoff-artifacts
description: Use when an Agentic-PM agent reads or writes a handoff file (Evidence Pack, Outcome Contract, Option Assessment, Product Slice, Gate A decision, Delivery evidence, Gate B review). Gives the chain, the file locations and the rules every handoff must meet.
user-invocable: false
---

# Handoff artifacts

Agents never pass work in chat. Each agent reads one handoff file and writes the next one. The templates are in `${CLAUDE_PLUGIN_ROOT}/references/handoffs/`.

## The chain

| # | File | Written by | Lane | Read by |
|---|------|-----------|------|---------|
| 1 | `evidence-pack.md` | research-agent | Product Lead | roadmap-agent |
| 2 | `outcome-contract.md` | roadmap-agent | Product Lead | prototype-agent, analytics-agent |
| 3 | `option-assessment.md` | prototype-agent | Product Lead | spec-design-agent |
| 4 | `product-slice.md` | spec-design-agent | Architect | Gate A, development-agent, qa-agent |
| 5 | `gate-a-decision.md` | human (Product Lead) | Product Lead | development-agent |
| 6 | `delivery-evidence.md` | development-agent (Verdict PENDING), then qa-agent (RELEASE or HOLD) | Engineer | analytics-agent |
| 7 | `gate-b-review.md` | analytics-agent prepares, human decides | Product Lead | research-agent (next cycle) |

## Where files go

In the user's project:

```
product/
  funnel.md
  features/<feature-slug>/<handoff files>
```

## Rules

1. Start from the template. Keep every `##` section, even if the content is "None".
2. Fill every `{{...}}` placeholder.
3. Use IDs: SRC-n for sources, E-n for findings, KPI-n and G-n for metrics, O-n for options, S-n for stories.
4. Trace down the chain. Every backlog item cites E-n. The Option Assessment records `Chosen: O-n` before the spec starts. Every story cites a KPI-n and an E-n. QA reports on every S-n. Gate B reports on every KPI-n and G-n.
5. An agent only starts when its upstream files exist.
6. No code before `gate-a-decision.md` says `Decision: GO`. Gate files are prepared with `Decision: PENDING`. Only a person sets the decision.
7. Score bands are 1 to 5 and confidence is 0 to 1. A raw number may follow a band, for example `2 (€20k)`.
8. After writing a file, run the checker and fix every issue before handoff:
   `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_handoffs.py product/features/<feature-slug>`
9. Update `product/funnel.md` with the new stage.
