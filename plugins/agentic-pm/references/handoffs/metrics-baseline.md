---
artifact: metrics-baseline
feature: {{feature-slug}}
written_by: analytics-agent
lane: product-lead
upstream: []
company_skills: []
status: {{draft | handed-off | done}}
---

# Metrics baseline: {{feature name}}

Where the numbers stand today, before research starts. Optional: a feature can also start at the Evidence Pack.

## Measurement

- Data: {{file, dashboard or query}}
- Before: {{period and method, for example "mean of 12 weeks, 2026-09-21 to 2026-12-07"}}
- Now: {{period and method}}
- Measured on: {{YYYY-MM-DD}}

## Metrics

The range holds the real number in 9 of 10 cases. A change whose range holds 0 can be chance.

| ID | Metric | Before | Now | Change and its range | Source |
|----|--------|--------|-----|----------------------|--------|
| M-1 | {{metric}} | {{value}} | {{value, or "no data yet"}} | {{"+2.1 (1.1 to 3.1): up", "-0.2 (-0.8 to 0.4): can be chance" or "too early"}} | {{file and column}} |

## Last cycle's targets

One row for every KPI and guardrail of the previous feature that engineers took live. Write "None." for a first cycle. Met is `yes` or `no` only when the whole range is on one side of the target. Else it is `too early`.

| ID | Baseline | Target | Now | Range | Met |
|----|----------|--------|-----|-------|-----|
| KPI-1 | {{value}} | {{value, or a limit such as "Not above 4"}} | {{value}} | {{"9.4% to 10.8%", or "too early"}} | {{yes \| no \| too early \| unknown}} |

## What the numbers say

- {{What moved, what did not, and other explanations}}

## Gaps

- {{Data that is missing, or "None."}}

## Handoff

- Next agent: research-agent. The Evidence Pack lists this file as a product-metrics source.
- `status: done` closes the feature here. Only `/agentic-pm:analytics` sets it, after the Product Lead says that no more work is needed.
