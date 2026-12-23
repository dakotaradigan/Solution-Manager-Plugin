---
artifact: outcome-contract
feature: transition-intake
written_by: roadmap-agent
lane: product-lead
upstream: [evidence-pack.md]
company_skills: []
status: handed-off
---

# Outcome Contract: Standard transition intake

## Outcome

Cut the wait from request to first proposal from 9 to 6 working days for standard cases, so that fewer prospects sign with someone else.

## KPIs

| ID | Metric | Baseline | Target | By when | How measured |
|----|--------|----------|--------|---------|--------------|
| KPI-1 | Median working days from request to first proposal (standard cases) | 9 | 6 | 2026-09-30 | Request and proposal times, weekly |
| KPI-2 | Median working days from request to complete information (standard cases) | 4 | 1 | 2026-06-30 | Request and completion times, weekly |

## Guardrails

Metrics that must not get worse.

| ID | Metric | Limit |
|----|--------|-------|
| G-1 | Proposals reworked after compliance review | Not above 26% |
| G-2 | Wash-sale violations across household accounts | 0 |

## Ranked backlog

Scored with the `prioritization-scoring` skill. Score = Value x Confidence / (Cost + Time to market). Cost, Time to market and Value are bands from 1 to 5. Confidence is from 0 to 1. You may add the raw number after a band, for example `2 (€20k)`.

| Rank | Item | Type | Cost | Time to market | Value | Confidence | Score | Evidence |
|------|------|------|------|----------------|-------|------------|-------|----------|
| 1 | Standard intake form with custodian file ingestion | customer-request | 3 | 2 (3 wk) | 4 | 0.75 | 0.60 | E-1, E-2, E-3, E-4 |
| 2 | Automated household wash-sale check | roadmap-item | 3 | 3 | 4 | 0.75 | 0.50 | E-7 |
| 3 | Request status tracking for RMs | customer-request | 1 | 1 | 2 | 0.5 | 0.50 | E-8 |
| 4 | Restriction checks before a proposal is built | customer-request | 3 | 3 | 3 | 0.75 | 0.38 | E-6 |
| 5 | Interactive proposal with tax vs tracking-error curve | strategic-bet | 4 | 4 | 4 | 0.5 | 0.25 | E-9 |
| 6 | Move the Excel model to a versioned system | tech-debt | 5 | 4 | 3 | 0.5 | 0.17 | E-10 |

## Picked feature

Standard intake form with custodian file ingestion (rank 1). A standard request waits 4 of its 9 days for missing information, and requests with no questions already take 6 days (E-2). So complete requests move KPI-2 to 1 day and KPI-1 to about 6. The 48 hours that one RM wants (E-11) also need faster modelling, so they are not a target here.

## Dependencies and risks

- The request log was put together by hand from emails. Owner: Product Lead. Mitigation: check 10 requests against the emails before Gate A.
- RMs may keep sending emails. Owner: Product Lead. Mitigation: agree with the RM team that the form is the only way in after a 4-week overlap.
- Nobody gave a cost. Owner: Architect. Mitigation: the tech lead confirms the cost band before Gate A.

## Handoff

- Next agent: prototype-agent
- Decision this contract supports: Option
