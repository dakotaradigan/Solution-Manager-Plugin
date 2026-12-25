---
artifact: product-slice
feature: transition-intake
written_by: spec-design-agent
lane: architect
upstream: [option-assessment.md, outcome-contract.md]
company_skills: []
status: handed-off
---

# Product Slice: Smart intake form

## Epic

RMs send transition requests through one form per household. The form does not accept an incomplete request, and it reads the custodian file at once. So the analyst starts with complete information (KPI-2), and the first proposal is ready sooner (KPI-1).

## Stories

### S-1 Submit one complete request per household

As an RM, I want to submit all accounts of a household in one form, so that nobody has to ask me for missing information later.

- Traces to: KPI-2
- Evidence: E-2
- Acceptance criteria:
  - [ ] Given a household with a taxable account, an IRA and a trust, when the RM adds all three and submits, then one request with three linked accounts is created.
  - [ ] Given an account without a type, a tax ID or a file, when the RM submits, then the form names each missing field and does not submit.

### S-2 Read the custodian file on upload

As a transition analyst, I want the custodian file read into positions, so that I do not spend the first day cleaning data.

- Traces to: KPI-1
- Evidence: E-3, E-4, E-5
- Acceptance criteria:
  - [ ] Given a Schwab CSV or a Fidelity pipe-delimited file, when it is uploaded, then its positions appear with quantity and cost basis.
  - [ ] Given a position that is not in the security master, when the file is read, then the position is listed for review and not dropped.
  - [ ] Given a position with no cost basis, when the file is read, then the cost basis stays empty and the position is listed for review.
  - [ ] Given a PDF, an image or another format, when it is uploaded, then it is accepted and flagged "manual parse".

### S-3 Confirm receipt and record each step

As an RM, I want a request ID at once, so that I know that the request arrived and when it was complete.

- Traces to: KPI-1, KPI-2
- Evidence: E-1, E-8
- Acceptance criteria:
  - [ ] Given a submitted request, when it is saved, then the RM sees a request ID and gets it by email.
  - [ ] Given a submitted request, when the analyst marks it complete or marks the proposal as sent, then the request stores that time once.

## Design

- Data: `TransitionRequest` (id, household, submitted_by, submitted_at, completed_at, proposal_sent_at), `Account` (request_id, type, tax_id), `HoldingsFile` (account_id, custodian, format, status), `ParsedPosition` (file_id, raw_symbol, security_id, quantity, cost_basis or empty).
- Interfaces: `POST /transition-requests` creates the request and its accounts. `POST /transition-requests/{id}/steps` records `complete` or `proposal_sent`. `POST /files` reads a file before the request is sent, so the RM sees problems at once.
- Events: `transition_request.submitted` starts the analyst queue and the receipt email. It holds the request ID and no tax ID.

```
Decision D-1: Which file formats to read first
Options: Schwab CSV and Fidelity pipe-delimited; all four custodians; a parsing vendor
Chosen: Schwab CSV and Fidelity pipe-delimited
Why: they cover half of the requests (E-4) at the lowest cost, and we learn if RMs use the form before we pay for more
Consequences: the other half stays "manual parse"; Pershing and BNY are the next slice if RMs use the form
```

```
Decision D-2: What to do when cost basis is missing
Options: refuse the file; store 0; accept the file and list the position for review
Chosen: accept the file and list the position for review
Why: it happens in 28% of requests (E-5), so a refusal would send RMs back to email, and a 0 would give a wrong tax result
Consequences: the analyst still asks the custodian, but knows on day one which positions need it
```

The slice does not change tax or wash-sale logic (G-2) or compliance review (G-1).

## Measurement

| ID | Event or field | Recorded when | New or existing |
|----|----------------|---------------|-----------------|
| KPI-1 | `submitted_at` to `proposal_sent_at`, in working days | The RM submits, and the analyst marks the proposal as sent (S-3) | new |
| KPI-2 | `submitted_at` to `completed_at`, in working days | The RM submits, and the analyst marks the request as complete (S-3) | new |
| G-1 | `compliance_rework` in the request log | Operations adds it by hand after the review | existing |
| G-2 | The compliance team's own list of violations | Compliance finds one | existing |

## Privacy and security

- Personal data: client names, tax IDs, account types and holdings. It stays in our own systems. Emails and events hold only the request ID.
- Who can see it: the RM who sent the request, the transition analysts and compliance.
- Kept for: the same time as other client records. Compliance confirms the period before the go-live.

## Rollout

- First: 5 RMs for 4 weeks, with email still open beside the form.
- Then: all RMs, when 4 of the 5 use the form for every standard request.
- Stop: the Product Lead turns the switch off when G-1 goes above 26%, or at 1 violation of G-2.
- Judge after: 12 weeks. The log has 40 standard requests in 3 months (SRC-6), so a few weeks say nothing about a median.

## Cost

- Estimate: one engineer for 3 weeks and an analyst for 3 days, about €30k. Storage for the files is about €50 a month. Cost 3, time to market 2.
- Confirmed by: Architect (sample), 2026-03-05

## NFRs

Format: Quality + Target + Conditions + Measurement.

- Speed: a file with 5,000 positions is read in 30 seconds or less under normal load, measured by an automated test.
- Completeness: 0 positions are lost under any readable input file, measured by comparing the lines with a position in the file with the stored positions.
- Privacy: 0 tax IDs appear in emails and events under any request, measured by a test that searches both for the tax IDs of the request.

## Test set

Custodian files never look the same twice, so one test for each criterion does not say if real files work.

- Good means: every position in the file is there with its numbers, and anything unclear is listed for review.
- Target: 90% of the cases. An analyst still corrects the rest by hand, as today for every file (E-3). The number is a guess: nobody counted the corrections.
- Never: a position disappears, or a missing cost basis looks like a real number.
- Judged by: Transition analyst (sample)

## Out of scope

- Status tracking after the receipt (in the backlog).
- Pershing DTCC and BNY XML files (D-1).
- Wash-sale and restriction checks (in the backlog).

## Handoff

- Next step: Gate A. The Product Lead approves this slice before any code.
- After GO: development-agent builds it.
