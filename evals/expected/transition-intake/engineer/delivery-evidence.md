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

## Acceptance results

One row for every acceptance criterion in the Product Slice.

| Story | Criterion | Result | Evidence |
|-------|-----------|--------|----------|
| S-1 | Household with taxable, IRA and trust: one request with three linked accounts | pass | tests/test_submit.py::test_s1_one_request_links_three_accounts |
| S-1 | Empty tax ID or account type: form names each missing field and does not submit | pass | tests/test_submit.py::test_s1_missing_fields_named_and_not_submitted |
| S-2 | Schwab or Fidelity CSV: positions parsed with quantity and cost basis | pass | tests/test_files.py::test_s2_schwab_and_fidelity_csv_parsed |
| S-2 | Position not in the security master: listed for analyst review, not dropped | pass | tests/test_files.py::test_s2_unmapped_position_listed_for_review |
| S-2 | PDF or image file: accepted and flagged "manual parse" | pass | tests/test_files.py::test_s2_pdf_or_image_flagged_manual_parse |
| S-3 | Submitted request: RM sees a request ID and gets it by email | pass | tests/test_submit.py::test_s3_receipt_id_shown_and_emailed |

## Test results

- Unit (`python3 -m unittest discover -s tests -t .`): 10 passed, 0 failed
- Switch off: the old behavior stays (test_switch_off_keeps_the_old_behavior)
- NFR parse time: 5,000 lots parsed in well under 30 seconds (test_nfr_5000_lots_parsed_under_30_seconds)
- NFR data integrity: file rows equal parsed plus flagged positions (test_nfr_no_position_silently_dropped)
- Verified at commit: n/a: reference build

## Known issues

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
