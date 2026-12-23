---
artifact: gate-b-decision
feature: {{feature-slug}}
written_by: human
lane: product-lead
upstream: [delivery-evidence.md, outcome-contract.md]
status: {{pending | decided}}
---

# Gate B decision record: {{feature name}}

The Product Lead decides if the build is ready for engineers. An agent may prepare this file with `Decision: PENDING`, but only a person sets the decision.

## Decision

Decision: {{PENDING | HAND-OFF | ANOTHER-ROUND | PIVOT | STOP}}

## What engineers would get

- Build: {{branch, commit and feature switch from the delivery evidence}}
- Results: {{acceptance results and test counts}}
- Open items: {{known issues and anything nobody could check, or "None."}}

## Rationale

{{Why, in the Product Lead's words}}

## What to change

- {{For ANOTHER-ROUND: what the next round must improve. For PIVOT: the new approach. Else "None."}}

## Decided by

- Name: {{Product Lead name, or "pending"}}
- Date: {{YYYY-MM-DD, or "pending"}}

## Handoff

- On HAND-OFF: `/agentic-pm:handoff` packs the branch and writes the PR text for engineers.
- On ANOTHER-ROUND: development-agent changes what is listed above, on the same branch. Then QA and Gate B again.
- On PIVOT: the next cycle starts at research in `product/features/<feature-slug>-<n>/`, with this file as a source.
- On STOP: the feature closes. The learnings go to "Sources waiting for research" in `product/funnel.md`.
