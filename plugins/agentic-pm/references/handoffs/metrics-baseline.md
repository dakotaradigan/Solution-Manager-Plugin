---
artifact: metrics-baseline
feature: {{feature-slug}}
written_by: analytics-agent
lane: product-lead
upstream: []
company_skills: []
status: {{draft | handed-off}}
---

# Metrics baseline: {{feature name}}

Where the numbers stand today, before research starts. Optional: a feature can also start at the Evidence Pack.

## Measurement

- Data: {{file, dashboard or query}}
- Before: {{period and method, for example "mean of 4 weeks, 2026-10-05 to 2026-10-26"}}
- Now: {{period and method}}
- Measured on: {{YYYY-MM-DD}}

## Metrics

| ID | Metric | Before | Now | Source |
|----|--------|--------|-----|--------|
| M-1 | {{metric}} | {{value}} | {{value, or "no data yet"}} | {{file and column}} |

## Last cycle's targets

One row for every KPI and guardrail of the previous feature that engineers took live. Write "None." for a first cycle.

| ID | Baseline | Target | Now | Met |
|----|----------|--------|-----|-----|
| KPI-1 | {{value}} | {{value, or a limit such as "Not above 4"}} | {{value}} | {{yes \| no \| unknown}} |

## What the numbers say

- {{What moved, what did not, and other explanations}}

## Gaps

- {{Data that is missing, or "None."}}

## Handoff

- Next agent: research-agent. The Evidence Pack lists this file as a product-metrics source.
