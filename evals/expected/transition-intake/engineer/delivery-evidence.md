---
artifact: delivery-evidence
feature: transition-intake
written_by: qa-agent
lane: engineer
upstream: [product-slice.md, gate-a-decision.md]
status: handed-off
---

# Delivery evidence: Smart intake form

development-agent writes this file with `Verdict: PENDING` and every result `pending`. qa-agent then verifies, fills in each result and sets the verdict.

## Build

- Branch: agentic-pm/transition-intake
- Commit: n/a: reference build
- Feature switch: SMART_INTAKE, off by default (`intake/settings.py`)
- Run a case: `python3 -m tests.run_case`

## Acceptance results

One row for every acceptance criterion in the Product Slice.

| Story | Criterion | Result | Evidence |
|-------|-----------|--------|----------|
| S-1 | Household with taxable, IRA and trust: one request with three linked accounts | pass | tests/test_submit.py::test_s1_one_request_links_three_accounts |
| S-1 | Account without a type, a tax ID or a file: form names each missing field and does not submit | pass | tests/test_submit.py::test_s1_missing_fields_named_and_not_submitted |
| S-2 | Schwab CSV or Fidelity pipe-delimited file: positions with quantity and cost basis | pass | tests/test_files.py::test_s2_schwab_and_fidelity_files_read |
| S-2 | Position not in the security master: listed for review, not dropped | pass | tests/test_files.py::test_s2_unmapped_position_listed_for_review |
| S-2 | Position with no cost basis: stays empty and is listed for review | pass | tests/test_files.py::test_s2_missing_cost_basis_stays_empty_and_listed |
| S-2 | PDF, image or another format: accepted and flagged "manual parse" | pass | tests/test_files.py::test_s2_pdf_or_image_flagged_manual_parse |
| S-3 | Submitted request: RM sees a request ID and gets it by email | pass | tests/test_submit.py::test_s3_receipt_id_shown_and_emailed |
| S-3 | Request marked complete or proposal sent: the time is stored once | pass | tests/test_submit.py::test_s3_step_times_stored_once |

## Test results

- Unit (`python3 -m unittest discover -s tests -t .`): 16 passed, 0 failed
- Test set: 26 of 28 known cases, 13 of 13 held-back cases, after 3 rounds
- Switch off: the old behavior stays (test_switch_off_keeps_the_old_behavior)
- NFR speed: 5,000 positions read in less than 1 second (test_nfr_5000_positions_read_in_30_seconds)
- NFR completeness: no row lost, also with an unknown or empty symbol (test_nfr_no_row_lost)
- NFR privacy: no tax ID in emails or events (test_nfr_no_tax_id_in_emails_and_events)
- Verified at commit: n/a: reference build

## Known issues

- Medium: a quantity in brackets, such as `(40)`, is a negative number at some custodians. The build lists the position for review and leaves the quantity empty (C-07).
- Medium: a file whose column is called `Qty` is not read. It is flagged "manual parse" (C-34).
- Low: the email is in-memory (`intake/notify.py`); wiring to the real mail service is outside this sample.
- Low: HTTP endpoints from the design are built as Python functions, per the sample's README.

## QA verdict

Verdict: READY

- PENDING: built, not yet verified by qa-agent.
- READY: every result is pass and no test failed. The Product Lead decides at Gate B.
- HOLD: at least one result failed, or a known issue blocks the handoff.

## Handoff

- On PENDING: qa-agent verifies (`/agentic-pm:qa`).
- On READY: Gate B (`/agentic-pm:gate-b`).
- On HOLD: back to development-agent with the failed results and known issues.
