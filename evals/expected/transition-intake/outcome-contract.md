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

Scored with the `prioritization-scoring` skill. Score = Reach x Value x Confidence / (Cost + Time to market). Reach is the share of the users that the KPI counts. Value is a band from 1 to 5, with what changes for each of them. Cost and Time to market are bands from 1 to 5. Confidence is from 0 to 1.

| Rank | Item | Type | Reach | Value | Confidence | Cost | Time to market | Score | Evidence |
|------|------|------|-------|-------|------------|------|----------------|-------|----------|
| 1 | Standard intake form with custodian file ingestion | customer-request | 85% (E-2) | 5 (KPI-1 -3 days) | 0.75 | 3 | 2 (3 wk) | 0.64 | E-1, E-2, E-3, E-4 |
| 2 | Request status tracking for RMs | customer-request | 100% (all) | 1 | 0.5 | 1 | 1 | 0.25 | E-8 |
| 3 | Move the Excel model to a versioned system | tech-debt | 100% (all) | 3 (KPI-1 -1 day) | 0.5 | 5 | 4 | 0.17 | E-10 |
| 4 | Interactive proposal with tax vs tracking-error curve | strategic-bet | 100% (all) | 1 | 0.5 | 4 | 4 | 0.06 | E-9 |
| 5 | Automated household wash-sale check | roadmap-item | 30% (guess) | 3 (KPI-1 -1 day) | 0.25 | 3 | 3 | 0.04 | E-7 |
| 6 | Restriction checks before a proposal is built | customer-request | 15% (E-6) | 1 | 0.75 | 3 | 3 | 0.02 | E-6 |

## Picked feature

Standard intake form with custodian file ingestion (rank 1). 85% of standard requests arrive incomplete, and they take 3 days longer than complete ones (E-2). So the form takes KPI-1 from 9 to about 6.5 days, and KPI-2 to 1 day. The last half day has to come from the file ingestion, because the analysts lose the first day to data cleaning (E-3). The 48 hours that one RM wants (E-11) also need faster modelling, so they are not a target here.

The wash-sale check and the restriction checks score low because they protect compliance, not speed (E-6, E-7). If compliance is a goal this year, give them their own feature and KPI.

## Dependencies and risks

- The request log was put together by hand from emails. Owner: Product Lead. Mitigation: check 10 requests against the emails before Gate A.
- RMs may keep sending emails. Owner: Product Lead. Mitigation: agree with the RM team that the form is the only way in after a 4-week overlap.
- Nobody gave a cost. Owner: Architect. Mitigation: the tech lead confirms the cost band before Gate A.

## Handoff

- Next agent: prototype-agent
- Decision this contract supports: Option
