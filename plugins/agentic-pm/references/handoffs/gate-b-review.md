---
artifact: gate-b-review
feature: {{feature-slug}}
written_by: analytics-agent
lane: product-lead
upstream: [delivery-evidence.md, outcome-contract.md]
status: {{pending | decided}}
---

# Gate B outcome review: {{feature name}}

analytics-agent writes the results and leaves `Decision: PENDING`. Only the Product Lead sets the decision.

## KPI results

| ID | Baseline | Target | Actual | Met |
|----|----------|--------|--------|-----|
| KPI-1 | {{value}} | {{value}} | {{value}} | {{yes \| no}} |

## Guardrail results

| ID | Limit | Actual | Held |
|----|-------|--------|------|
| G-1 | {{limit}} | {{value}} | {{yes \| no}} |

## Decision

Decision: {{PENDING | CONTINUE | PIVOT | STOP}}

## Learnings

- {{What we learned}}

## New sources for research

- {{Finding that goes back into the funnel as a product-metrics source}}

## Decided by

- Name: {{Product Lead name, or "pending"}}
- Date: {{YYYY-MM-DD, or "pending"}}

## Handoff

- On CONTINUE or PIVOT: start the next cycle in `product/features/<feature-slug>-<n>/`. Its Evidence Pack lists this review as a product-metrics source.
- On STOP: the feature closes. The learnings go to "Sources waiting for research" in `product/funnel.md`.
