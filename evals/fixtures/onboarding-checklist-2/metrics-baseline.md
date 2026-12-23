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
- Before: mean of the 4 weeks before the go-live on 2026-12-14 (2026-11-16 to 2026-12-07)
- Now: latest full week (2027-03-29)
- Measured on: 2027-03-31

## Metrics

| ID | Metric | Before | Now | Source |
|----|--------|--------|-----|--------|
| M-1 | Trial-to-paid conversion | 8% | 10.2% | trial-funnel.csv, trial_to_paid_pct |
| M-2 | Trials that invite a teammate by day 3 | 38.3% | 57% | trial-funnel.csv, invite_by_day3_pct |
| M-3 | Day-1 support tickets per 100 trials | 3.3 | 3.1 | trial-funnel.csv, day1_tickets_per_100 |

## Last cycle's targets

| ID | Baseline | Target | Now | Met |
|----|----------|--------|-----|-----|
| KPI-1 | 8% | 11% | 10.2% | no |
| KPI-2 | 38% | 55% | 57% | yes |
| G-1 | n/a | Not above 4 | 3.1 | yes |

## What the numbers say

- Invites reached the target 3 weeks after the go-live and stay at 57%.
- Conversion rose from 8% to 10.2%, but it has not moved since February. The next gap is after the invite.
- Trials also grew in the same period, so the checklist may not explain all of the change.

## Gaps

- No data on invited teammates who never log in.

## Handoff

- Next agent: research-agent. The Evidence Pack lists this file as a product-metrics source.
