---
artifact: gate-a-decision
feature: transition-intake
written_by: human
lane: product-lead
upstream: [product-slice.md, option-assessment.md]
status: decided
---

# Gate A decision record: Smart intake form

The Product Lead approves the finished Product Slice before any code is written. An agent may prepare this file with `Decision: PENDING`, but only a person sets the decision.

## Decision

Decision: GO

## Chosen option

O-1 Smart intake form

## Rationale

Slice summary for the Product Lead: 3 stories (one household request, file parsing on upload, receipt), all traced to KPI-1 or KPI-2. Parses Schwab and Fidelity CSV first (D-1). No change to tax or wash-sale logic.

## Conditions

- Parse Schwab and Fidelity only; other formats stay "manual parse" (D-1).

## Decided by

- Name: Product Lead (sample)
- Date: 2027-01-11

## Handoff

- On GO: development-agent builds the Product Slice on a local branch.
- On REWORK: back to spec-design-agent (slice) or prototype-agent (option). That agent archives this file when the rework is done.
- On NO-GO: the feature closes. roadmap-agent picks the next backlog item.
