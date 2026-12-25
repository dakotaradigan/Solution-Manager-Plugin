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

{{Data, interfaces, events and UI that the stories need.}}

## Measurement

One row for each KPI that the stories trace to, and for each guardrail.

| ID | Event or field | Recorded when | New or existing |
|----|----------------|---------------|-----------------|
| KPI-1 | {{`event.name` or a field that a report can read}} | {{what the user or the system does}} | {{new \| existing}} |

## Privacy and security

- Personal data: {{what data about people this slice reads, stores or sends, and where it goes, or "none"}}
- Who can see it: {{people or roles}}
- Kept for: {{how long, and how it is deleted}}

## Rollout

{{If nobody uses it directly, such as a document, write "n/a: <reason>" and no lines.}}

- First: {{who gets it first, with a number, and for how long}}
- Then: {{what must be true before everyone gets it}}
- Stop: {{who turns it off, and at which number of G-1}}
- Judge after: {{weeks, and why that is enough data}}

## Cost

- Estimate: {{what it takes to build and run, and how long}}. Cost {{1-5}}, time to market {{1-5}}.
- Confirmed by: {{the person who knows the code, and the date, or "nobody yet"}}

## NFRs

Format: Quality + Target + Conditions + Measurement.

- {{Quality}}: {{Target}} under {{Conditions}}, measured by {{Measurement}}.

## Test set

{{If each criterion has one right answer, write "n/a: <reason>" and no lines. Else say what a good output is. AI answers, matches and files from outside always need this.}}

- Good means: {{what a person who does this job would accept}}
- Target: {{the share of the test cases that must pass, for example 90%}}
- Never: {{what may not happen in any case}}
- Judged by: {{the person who says if an output is good: who does this job, else the Product Lead}}

## Out of scope

- {{What this slice does not do}}

## Handoff

- Next step: Gate A. The Product Lead approves this slice before any code.
- After GO: development-agent builds it.
