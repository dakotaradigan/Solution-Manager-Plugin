---
artifact: gate-a-decision
feature: {{feature-slug}}
written_by: human
lane: product-lead
upstream: [option-assessment.md]
status: decided
---

# Gate A decision record: {{feature name}}

## Decision

Decision: {{GO | NO-GO | REWORK}}

## Chosen option

{{O-n and its short name}}

## Rationale

{{Why. Point to KPIs, evidence and the comparison.}}

## Conditions

- {{Any condition on the go, such as a scope limit or a date}}

## Decided by

- Name: {{Product Lead name}}
- Date: {{YYYY-MM-DD}}

## Handoff

- On GO: spec-design-agent writes the Product Slice, then development-agent builds it.
- On NO-GO or REWORK: back to prototype-agent or roadmap-agent.
