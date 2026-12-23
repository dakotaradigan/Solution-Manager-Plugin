---
artifact: product-slice
feature: {{feature-slug}}
written_by: spec-design-agent
lane: architect
upstream: [option-assessment.md, outcome-contract.md]
company_skills: []
status: {{draft | handed-off}}
---

# Product Slice: {{feature name}}

## Epic

{{One paragraph. What ships, for whom, and which KPI it moves.}}

## Stories

### S-1 {{story title}}

As a {{user}}, I want {{capability}}, so that {{benefit}}.

- Traces to: {{KPI-1}}
- Evidence: {{E-1}}
- Acceptance criteria:
  - [ ] Given {{context}}, when {{action}}, then {{result}}.

## Design

{{Data, interfaces, events and UI that the stories need. Use the kept domain skills: canonical-data, api-contracts, event-integration.}}

## NFRs

Format: Quality + Target + Conditions + Measurement.

- {{Quality}}: {{Target}} under {{Conditions}}, measured by {{Measurement}}.

## Out of scope

- {{What this slice does not do}}

## Handoff

- Next step: Gate A. The Product Lead approves this slice before any code.
- After GO: development-agent builds it.
