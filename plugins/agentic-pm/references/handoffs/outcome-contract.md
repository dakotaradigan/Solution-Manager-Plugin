---
artifact: outcome-contract
feature: {{feature-slug}}
written_by: roadmap-agent
lane: product-lead
upstream: [evidence-pack.md]
company_skills: []
status: {{draft | handed-off}}
---

# Outcome Contract: {{feature name}}

## Outcome

{{The metric move we want, in one sentence. Example: "Raise trial-to-paid conversion from 8% to 11% within one quarter."}}

## KPIs

| ID | Metric | Baseline | Target | By when | How measured |
|----|--------|----------|--------|---------|--------------|
| KPI-1 | {{metric}} | {{value}} | {{value}} | {{date}} | {{dashboard, query, event}} |

## Guardrails

Metrics that must not get worse.

| ID | Metric | Limit |
|----|--------|-------|
| G-1 | {{metric}} | {{limit}} |

## Ranked backlog

Scored with the `prioritization-scoring` skill. Score = Value x Confidence / (Cost + Time to market). Cost, Time to market and Value are bands from 1 to 5. Confidence is from 0 to 1. You may add the raw number after a band, for example `2 (€20k)`.

| Rank | Item | Type | Cost | Time to market | Value | Confidence | Score | Evidence |
|------|------|------|------|----------------|-------|------------|-------|----------|
| 1 | {{item}} | {{strategic-bet \| roadmap-item \| customer-request \| tech-debt \| analytics-finding}} | {{1-5}} | {{1-5}} | {{1-5}} | {{0-1}} | {{score}} | {{E-1}} |

## Picked feature

{{The rank-1 item, or the item picked and why it differs from rank 1. How far it moves each KPI, and why you expect that (E-n). If it cannot reach a target alone, say what else must ship.}}

## Dependencies and risks

- {{dependency or risk, owner, mitigation}}

## Handoff

- Next agent: prototype-agent
- Decision this contract supports: Option
