---
artifact: product-slice
feature: transition-intake
written_by: spec-design-agent
lane: architect
upstream: [option-assessment.md, outcome-contract.md]
status: handed-off
---

# Product Slice: Smart intake form

## Epic

RMs submit transition requests through one form per household, with required fields and a custodian file per account. Files are parsed on upload, so the analyst starts with clean holdings. This cuts the request-to-proposal time (KPI-1).

## Stories

### S-1 Submit one complete request per household

As an RM, I want to submit all accounts of a household in one form, so that the analyst gets a complete, linked request.

- Traces to: KPI-1
- Evidence: E-2
- Acceptance criteria:
  - [ ] Given a household with a taxable account, an IRA and a trust, when the RM adds all three and submits, then one request with three linked accounts is created.
  - [ ] Given the tax ID or account type is empty, when the RM presses Submit, then the form names each missing field and does not submit.

### S-2 Parse custodian files on upload

As a transition analyst, I want uploaded custodian files parsed into holdings, so that I do not spend the first day cleaning data.

- Traces to: KPI-1
- Evidence: E-3
- Acceptance criteria:
  - [ ] Given a Schwab or Fidelity CSV, when it is uploaded, then its positions appear as parsed holdings with quantity and cost basis.
  - [ ] Given a position that does not map to the security master, when parsing ends, then it is listed for analyst review instead of being dropped.
  - [ ] Given a PDF or image file, when it is uploaded, then it is accepted and flagged "manual parse".

### S-3 Confirm receipt to the RM

As an RM, I want a request ID as soon as I submit, so that I know the request arrived.

- Traces to: KPI-2
- Evidence: E-5
- Acceptance criteria:
  - [ ] Given a submitted request, when it is saved, then the RM sees a request ID and gets it by email.

## Design

- Data: `TransitionRequest` (id, household, submitted_by, submitted_at), `Account` (request_id, type, tax_id), `HoldingsFile` (account_id, custodian, format, status), `ParsedPosition` (file_id, security_id or raw_symbol, quantity, cost_basis, mapped).
- Interfaces: `POST /transition-requests` creates the request and accounts; `POST /transition-requests/{id}/accounts/{account_id}/files` uploads a file.
- Events: `transition_request.submitted` (starts the analyst queue and the receipt email).

```
Decision D-1: Which custodian formats to parse first
Options: Schwab and Fidelity CSV only; all four formats; a parsing vendor
Chosen: Schwab and Fidelity CSV only
Why: they cover most files today (E-3), lowest cost and fastest to ship; other formats fall back to "manual parse"
Consequences: Pershing and BNY files stay manual for now; adding them is a later slice
```

The slice does not change tax or wash-sale logic, so guardrail G-1 is not at risk.

## NFRs

Format: Quality + Target + Conditions + Measurement.

- Parse time: a CSV of up to 5,000 lots is parsed in under 30 seconds under normal load, measured by upload-to-parsed timestamps.
- Data integrity: 0 positions silently dropped under any input, measured by comparing file row counts with parsed plus flagged positions.

## Out of scope

- Request status tracking beyond the receipt (backlog item 3).
- Pershing DTCC and BNY XML parsing.
- Automated wash-sale checks (backlog item 2).

## Handoff

- Next step: Gate A. The Product Lead approves this slice before any code.
- After GO: development-agent builds it.
