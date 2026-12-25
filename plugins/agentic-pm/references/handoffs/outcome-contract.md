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

Scored with the `prioritization-scoring` skill. Score = Reach x Value x Confidence / (Cost + Time to market). Reach is the share of the users that the KPI counts. Value is a band from 1 to 5, with what changes for each of them. Cost and Time to market are bands from 1 to 5. Confidence is from 0 to 1.

| Rank | Item | Type | Reach | Value | Confidence | Cost | Time to market | Score | Evidence |
|------|------|------|-------|-------|------------|------|----------------|-------|----------|
| 1 | {{item}} | {{strategic-bet \| roadmap-item \| customer-request \| tech-debt \| analytics-finding}} | {{40% (E-1), 100% (all) or 40% (guess)}} | {{1-5}} (KPI-1 {{+ or - what changes}}) | {{0-1}} | {{1-5}} | {{1-5}} | {{score}} | {{E-1}} |

## Picked feature

{{The name of the picked item, and why. Reach x what changes: where does that take the KPI, and why do you expect that (E-n)? If it cannot reach the target alone, say what else must ship.}}

{{Only when another score is near the score of the pick, or above it: "Close call: <item>. <why the pick wins, and what would settle it>". Only when the Product Lead has a reason that no score has: "Product Lead's call: <why> (<name>, <YYYY-MM-DD>)"}}

## Dependencies and risks

- {{dependency or risk, owner, mitigation}}

## Handoff

- Next agent: prototype-agent
- Decision this contract supports: Option
