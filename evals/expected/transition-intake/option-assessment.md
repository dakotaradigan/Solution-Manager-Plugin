---
artifact: option-assessment
feature: transition-intake
written_by: prototype-agent
lane: product-lead
upstream: [outcome-contract.md]
company_skills: []
status: handed-off
---

# Option Assessment: Standard transition intake

## Options

- **O-1** Smart intake form: one web form per household, with required fields and a custodian file for each account. It checks the file at once. Prototype: prototypes/o-1-smart-intake-form/.
- **O-2** Email-in parser: RMs keep emailing one address, and a parser reads what it can. Prototype: prototypes/o-2-email-parser/.
- **O-3** Intake template: a spreadsheet template and checklist attached to the email. Prototype: prototypes/o-3-intake-template/.

## What the prototypes showed

- **O-1** It takes a household with several accounts, names each missing field, and lists positions with no cost basis before the RM submits. It reads two formats, which cover half of the requests (E-4). Not tested with users yet. Plan: prototypes/test-plan.md.
- **O-2** In the walkthrough, 2 of 3 typical emails still needed a question to the RM. Not tested with users yet. Plan: prototypes/test-plan.md.
- **O-3** Nothing enforces the template, so a request can still arrive incomplete. Not tested with users yet. Plan: prototypes/test-plan.md.

## Comparison

| Option | Cost | Time to market | Value | Confidence | Score | Main risk |
|--------|------|----------------|-------|------------|-------|-----------|
| O-1 | 3 | 2 (3 wk) | 4 | 0.5 | 0.40 | RMs keep emailing. Easy to undo: the form can sit beside email. |
| O-3 | 1 | 2 (2 wk) | 2 | 0.5 | 0.33 | RMs ignore the template. Easy to undo. |
| O-2 | 3 | 3 | 3 | 0.5 | 0.25 | The parser misses PDFs and screenshots. Hard to undo when RMs rely on it. |

## Chosen option

Chosen: O-1

The smart intake form has the top score. It is the only option that stops an incomplete request before it is sent, and that wait is the largest part we can remove (KPI-2, then KPI-1). No RM has tried it yet. The test plan needs 5 people and one afternoon, so do it before the build starts.

## Handoff

- Next agent: spec-design-agent (writes the Product Slice for the chosen option)
- Decision this assessment records: Option
