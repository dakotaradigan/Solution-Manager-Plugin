---
artifact: outcome-contract
feature: transition-intake
written_by: roadmap-agent
lane: product-lead
upstream: [evidence-pack.md]
status: handed-off
---

# Outcome Contract: Standard transition intake

## Outcome

Cut the time from transition request to first proposal from weeks to 48 hours for standard cases.

## KPIs

| ID | Metric | Baseline | Target | By when | How measured |
|----|--------|----------|--------|---------|--------------|
| KPI-1 | Median hours from request to first proposal (standard cases) | unknown (3 to 5 days reported) | 48 | 2026-06-30 | Request and proposal timestamps |
| KPI-2 | Turnaround satisfaction (survey, 1 to 5) | 1.9 | 3.5 | 2026-09-30 | Repeat of the workflow survey |

## Guardrails

Metrics that must not get worse.

| ID | Metric | Limit |
|----|--------|-------|
| G-1 | Wash-sale violations across household accounts | 0 |
| G-2 | Proposals reworked after compliance review | Not above today's rate |

## Ranked backlog

Scored with the `prioritization-scoring` skill. Score = Value x Confidence / (Cost + Time to market). Cost, Time to market and Value are bands from 1 to 5. Confidence is from 0 to 1. You may add the raw number after a band, for example `2 (€20k)`.

| Rank | Item | Type | Cost | Time to market | Value | Confidence | Score | Evidence |
|------|------|------|------|----------------|-------|------------|-------|----------|
| 1 | Standard intake form with custodian file ingestion | customer-request | 3 | 2 (3 wk) | 5 | 0.75 | 0.75 | E-1, E-2, E-3 |
| 2 | Automated household wash-sale check | roadmap-item | 3 | 2 | 4 | 0.75 | 0.60 | E-4 |
| 3 | Request status tracking for RMs | customer-request | 1 | 1 | 2 | 0.5 | 0.50 | E-5 |
| 4 | Interactive proposal with tax vs tracking-error curve | strategic-bet | 4 | 4 | 4 | 0.5 | 0.25 | E-6 |
| 5 | Move the Excel model to a versioned system | tech-debt | 5 | 4 | 3 | 0.75 | 0.25 | E-7 |

## Picked feature

Standard intake form with custodian file ingestion (rank 1). It removes the first day of cleanup and the back-and-forth, which feed every later step.

## Dependencies and risks

- KPI-1 has no measured baseline. Owner: Product Lead. Mitigation: pull 2 quarters of request and proposal dates before Gate A.
- RMs want speed, analysts want complete data (E-8). Owner: Architect. Mitigation: the form makes required fields explicit up front.

## Handoff

- Next agent: prototype-agent
- Decision this contract supports: Option
