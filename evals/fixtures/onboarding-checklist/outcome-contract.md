---
artifact: outcome-contract
feature: onboarding-checklist
written_by: roadmap-agent
lane: product-lead
upstream: [evidence-pack.md]
status: handed-off
---

# Outcome Contract: Onboarding checklist

## Outcome

Raise trial-to-paid conversion from 8% to 11% by the end of Q1 2027.

## KPIs

| ID | Metric | Baseline | Target | By when | How measured |
|----|--------|----------|--------|---------|--------------|
| KPI-1 | Trial-to-paid conversion | 8% | 11% | 2027-03-31 | Billing events, weekly cohort |
| KPI-2 | Trials that invite a teammate by day 3 | 38% | 55% | 2027-02-28 | Product analytics funnel |

## Guardrails

Metrics that must not get worse.

| ID | Metric | Limit |
|----|--------|-------|
| G-1 | Day-1 support tickets per 100 trials | Not above 4 |

## Ranked backlog

Scored with the `prioritization-scoring` skill. Score = Value x Confidence / (Cost + Time to market). Cost, Time to market and Value are bands from 1 to 5. Confidence is from 0 to 1.

| Rank | Item | Type | Cost | Time to market | Value | Confidence | Score | Evidence |
|------|------|------|------|----------------|-------|------------|-------|----------|
| 1 | Onboarding checklist | customer-request | 2 | 1 | 4 | 0.75 | 1.00 | E-1, E-2 |
| 2 | Usage-based trial extension | strategic-bet | 2 | 2 | 3 | 0.5 | 0.38 | E-1 |
| 3 | CSV import rewrite | tech-debt | 4 | 3 | 3 | 0.5 | 0.21 | E-3 |

## Picked feature

Onboarding checklist (rank 1). It puts "Invite a teammate" in front of every new user, which moves KPI-2. Trials with an invite convert at 17.7% and the others at 2% (E-1). If 55% invite and the rates stay the same, conversion goes to about 10.6%, so KPI-1 also needs better first steps (E-2).

## Dependencies and risks

- Needs the invite API from the Accounts team. Owner: Architect. Mitigation: confirm the API before Gate A.

## Handoff

- Next agent: prototype-agent
- Decision this contract supports: Option
