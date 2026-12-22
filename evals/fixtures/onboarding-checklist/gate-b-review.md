---
artifact: gate-b-review
feature: onboarding-checklist
written_by: analytics-agent
lane: product-lead
upstream: [delivery-evidence.md, outcome-contract.md]
status: decided
---

# Gate B outcome review: Onboarding checklist

## Measurement

- Released: 2026-12-14
- Data: sample-data/metrics/trial-funnel.csv
- Baseline: the Outcome Contract baselines
- Actual: latest full week (2027-03-29)
- Measured on: 2027-03-31

## KPI results

| ID | Baseline | Target | Actual | Met |
|----|----------|--------|--------|-----|
| KPI-1 | 8% | 11% | 10.2% | no |
| KPI-2 | 38% | 55% | 57% | yes |

## Guardrail results

| ID | Limit | Actual | Held |
|----|-------|--------|------|
| G-1 | Not above 4 | 3.1 | yes |

## Decision

Decision: CONTINUE

## Learnings

- The invite step works. Conversion is still short of target, so the next gap is after the invite.

## New sources for research

- Invited teammates who never log in (product-metrics source for the next cycle).

## Decided by

- Name: Product Lead (sample)
- Date: 2027-03-31

## Handoff

- On CONTINUE or PIVOT: start the next cycle in `product/features/onboarding-checklist-2/`. Its Evidence Pack lists this review as a product-metrics source.
- On STOP: the feature closes. The learnings go to "Sources waiting for research" in `product/funnel.md`.
