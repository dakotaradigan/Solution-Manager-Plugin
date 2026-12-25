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

Scored with the `prioritization-scoring` skill. Score = Reach x Value x Confidence / (Cost + Time to market). Reach is the share of the users that the KPI counts. Value is a band from 1 to 5, with what changes for each of them. Cost and Time to market are bands from 1 to 5. Confidence is from 0 to 1.

| Rank | Item | Type | Reach | Value | Confidence | Cost | Time to market | Score | Evidence |
|------|------|------|-------|-------|------------|------|----------------|-------|----------|
| 1 | Onboarding checklist | customer-request | 62% (E-1) | 5 (KPI-1 +4.3 points) | 0.75 | 2 | 1 | 0.78 | E-1, E-2 |
| 2 | Usage-based trial extension | strategic-bet | 62% (E-1) | 3 (KPI-1 +1 point) | 0.5 | 2 | 2 | 0.23 | E-1 |
| 3 | CSV import rewrite | tech-debt | 10% (guess) | 4 (KPI-1 +2 points) | 0.25 | 4 | 3 | 0.01 | E-3 |

## Picked feature

Onboarding checklist (rank 1). It puts "Invite a teammate" in front of every new user, which moves KPI-2. Trials with an invite convert at 17.7% and the others at 2% (E-1). If 55% invite and the rates stay the same, the 62% who never invite today convert 4.3 points better. That takes KPI-1 to about 10.7%, so it also needs better first steps (E-2).

## Dependencies and risks

- Needs the invite API from the Accounts team. Owner: Architect. Mitigation: confirm the API before Gate A.

## Handoff

- Next agent: prototype-agent
- Decision this contract supports: Option
