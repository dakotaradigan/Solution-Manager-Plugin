---
artifact: gate-a-decision
feature: transition-intake
written_by: human
lane: product-lead
upstream: [product-slice.md, option-assessment.md]
status: decided
---

# Gate A decision record: Smart intake form

The Product Lead approves the finished Product Slice before any code is written. Only a person sets the decision. No agent can write this file.

## Decision

Decision: GO

## Chosen option

O-1 Smart intake form

## Rationale

A standard request waits 4 of its 9 days for missing information (E-2). The form removes that wait, and it is the smallest step that can. The slice has 3 stories, and the design records both KPIs.

## Conditions

- 5 RMs try the prototype with a real past request before the switch goes on for everyone.
- Read Schwab and Fidelity files only. Other formats stay "manual parse" (D-1).

## Decided by

- Name: Product Lead (sample)
- Date: 2026-03-09
- Approved version: 523549c575

## Handoff

- On GO: development-agent builds the Product Slice on a local branch.
- On REWORK: back to spec-design-agent (slice) or prototype-agent (option). That agent archives this file when the rework is done.
- On NO-GO: the feature closes. roadmap-agent picks the next backlog item.
