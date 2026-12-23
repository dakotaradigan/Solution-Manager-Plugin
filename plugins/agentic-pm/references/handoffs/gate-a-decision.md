---
artifact: gate-a-decision
feature: {{feature-slug}}
written_by: human
lane: product-lead
upstream: [product-slice.md, option-assessment.md]
status: {{pending | decided}}
---

# Gate A decision record: {{feature name}}

The Product Lead approves the finished Product Slice before any code is written. An agent may prepare this file with `Decision: PENDING`, but only a person sets the decision.

## Decision

Decision: {{PENDING | GO | NO-GO | REWORK}}

## Chosen option

{{O-n and its short name. Must match "Chosen:" in the Option Assessment.}}

## Rationale

{{Why. Point to KPIs, evidence, the option comparison and the slice.}}

## Conditions

- {{Any condition on the go, such as a scope limit or a date. For REWORK, the first line is "Rework: slice" or "Rework: option"}}

## Decided by

- Name: {{Product Lead name, or "pending"}}
- Date: {{YYYY-MM-DD, or "pending"}}

## Handoff

- On GO: development-agent builds the Product Slice on a branch and opens a draft PR.
- On REWORK: back to spec-design-agent (slice) or prototype-agent (option). That agent archives this file when the rework is done.
- On NO-GO: the feature closes. roadmap-agent picks the next backlog item.
