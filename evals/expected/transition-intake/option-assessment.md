---
artifact: option-assessment
feature: transition-intake
written_by: prototype-agent
lane: product-lead
upstream: [outcome-contract.md]
status: handed-off
---

# Option Assessment: Standard transition intake

## Options

- **O-1** Smart intake form: one web form per household, with required fields and a custodian file upload per account. Prototype: prototypes/o-1-smart-intake-form/.
- **O-2** Email-in parser: RMs keep emailing one address, and a parser extracts what it can. Prototype: prototypes/o-2-email-parser/.
- **O-3** Intake template: a spreadsheet template and checklist attached to the email. Prototype: prototypes/o-3-intake-template/.

## What the prototypes showed

- **O-1** The form blocks submit until tax ID, account type and file are present, and takes all household accounts in one request. Not tested with users yet.
- **O-2** In the walkthrough, 2 of 3 typical emails still needed a follow-up. Not tested with users yet.
- **O-3** Nothing enforces the template, so mixed formats remain. Not tested with users yet.

## Comparison

| Option | Cost | Time to market | Value | Confidence | Score | Main risk |
|--------|------|----------------|-------|------------|-------|-----------|
| O-1 | 3 | 2 (3 wk) | 5 | 0.5 | 0.50 | RMs keep emailing anyway. Reversible: the form can sit beside email. |
| O-3 | 1 | 2 | 2 | 0.5 | 0.33 | Template ignored. Fully reversible. |
| O-2 | 3 | 3 | 3 | 0.5 | 0.25 | Parser misses most PDFs and screenshots. Hard to undo once RMs rely on it. |

## Chosen option

Chosen: O-1

The smart intake form has the top score. It removes the missing-field back-and-forth (E-2) and gives the analyst structured files on day one (E-3), which moves KPI-1.

## Handoff

- Next agent: spec-design-agent (writes the Product Slice for the chosen option)
- Decision this assessment records: Option
