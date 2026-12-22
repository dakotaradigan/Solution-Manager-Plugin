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

## Measurement

- Released: {{date the change went live}}
- Data: {{file, dashboard or query per KPI}}
- Baseline: {{the Outcome Contract baseline, or the mean of N periods before release}}
- Actual: {{latest period, or the mean of the last N periods after release}}
- Measured on: {{YYYY-MM-DD}}

## KPI results

One row for every KPI in the Outcome Contract. Met is `unknown` only when there is no data yet; say why under Learnings.

| ID | Baseline | Target | Actual | Met |
|----|----------|--------|--------|-----|
| KPI-1 | {{value}} | {{value}} | {{value}} | {{yes \| no \| unknown}} |

## Guardrail results

One row for every guardrail in the Outcome Contract.

| ID | Limit | Actual | Held |
|----|-------|--------|------|
| G-1 | {{limit}} | {{value}} | {{yes \| no \| unknown}} |

## Decision

Decision: {{PENDING | CONTINUE | PIVOT | STOP}}

## Learnings

- {{What we learned, including analytics-agent's reading of the results. A recommendation is advice, not the decision.}}

## New sources for research

- {{Finding that goes back into the funnel as a product-metrics source}}

## Decided by

- Name: {{Product Lead name, or "pending"}}
- Date: {{YYYY-MM-DD, or "pending"}}

## Handoff

- On CONTINUE or PIVOT: start the next cycle in `product/features/<feature-slug>-<n>/`. Its Evidence Pack lists this review as a product-metrics source.
- On STOP: the feature closes. The learnings go to "Sources waiting for research" in `product/funnel.md`.
