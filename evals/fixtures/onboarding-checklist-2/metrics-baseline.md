---
artifact: metrics-baseline
feature: onboarding-checklist-2
written_by: analytics-agent
lane: product-lead
upstream: []
status: handed-off
---

# Metrics baseline: Onboarding checklist, cycle 2

## Measurement

- Data: sample-data/metrics/trial-funnel.csv
- Before: mean of the 10 weeks before the go-live on 2026-12-14 (2026-10-05 to 2026-12-07)
- Now: mean of the last 12 weeks (2027-01-11 to 2027-03-29)
- Measured on: 2027-03-31

## Metrics

The range holds the real number in 9 of 10 cases. A change whose range holds 0 can be chance.

| ID | Metric | Before | Now | Change and its range | Source |
|----|--------|--------|-----|----------------------|--------|
| M-1 | Trial-to-paid conversion | 8% | 10.1% | +2.1 (1.2 to 3.1): up | trial-funnel.csv, trial_to_paid_pct |
| M-2 | Trials that invite a teammate by day 3 | 38% | 56.8% | +18.8 (17.2 to 20.5): up | trial-funnel.csv, invite_by_day3_pct |
| M-3 | Day-1 support tickets per 100 trials | 3.3 | 3.1 | -0.2 (-0.8 to 0.4): can be chance | trial-funnel.csv, day1_tickets_per_100 |

## Last cycle's targets

| ID | Baseline | Target | Now | Range | Met |
|----|----------|--------|-----|-------|-----|
| KPI-1 | 8% | 11% | 10.1% | 9.5% to 10.8% | no |
| KPI-2 | 38% | 55% | 56.8% | 55.8% to 57.9% | yes |
| G-1 | n/a | Not above 4 | 3.1 | 2.7 to 3.5 | yes |

## What the numbers say

- Invites are above the target, and they have not moved since the end of January.
- Conversion rose from 8% to 10.1%. It is below the target of 11%, also at the top of its range. The next gap is after the invite.
- Support tickets did not change more than they do by chance.
- Trials also grew in the same period, so the checklist may not explain all of the change.

## Gaps

- No data on invited teammates who never log in.

## Handoff

- Next agent: research-agent. The Evidence Pack lists this file as a product-metrics source.
