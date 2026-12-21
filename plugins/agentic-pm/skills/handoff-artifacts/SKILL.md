---
name: handoff-artifacts
description: Use when an Agentic-PM agent reads or writes a handoff file (Evidence Pack, Outcome Contract, Option Assessment, Gate A decision, Product Slice, Delivery evidence, Gate B review). Gives the chain, the file locations and the rules every handoff must meet.
---

# Handoff artifacts

Agents never pass work in chat. Each agent reads one handoff file and writes the next one. The templates are in `references/handoffs/`.

## The chain

| # | File | Written by | Lane | Read by |
|---|------|-----------|------|---------|
| 1 | `evidence-pack.md` | research-agent | Product Lead | roadmap-agent |
| 2 | `outcome-contract.md` | roadmap-agent | Product Lead | prototype-agent, analytics-agent |
| 3 | `option-assessment.md` | prototype-agent | Product Lead | Gate A, spec-design-agent |
| 4 | `gate-a-decision.md` | human (Product Lead) | Product Lead | spec-design-agent, development-agent |
| 5 | `product-slice.md` | spec-design-agent | Architect | development-agent, qa-agent |
| 6 | `delivery-evidence.md` | qa-agent | Engineer | analytics-agent |
| 7 | `gate-b-review.md` | analytics-agent, decided by human | Product Lead | research-agent (next cycle) |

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
4. Trace down the chain. Every backlog item cites E-n. Every story cites a KPI-n and an E-n. QA reports on every S-n. Gate B reports on every KPI-n.
5. An agent only starts when its upstream file exists.
6. No build work before `gate-a-decision.md` says `Decision: GO`.
7. After writing a file, run the checker and fix every issue before handoff:
   `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_handoffs.py product/features/<feature-slug>`
8. Update `product/funnel.md` with the new stage.
