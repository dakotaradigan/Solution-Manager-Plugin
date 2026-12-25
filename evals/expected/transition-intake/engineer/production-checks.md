# Production checks: transition-intake

## Build

- Commit: n/a: reference build
- Score: 14 of 16 checks pass (87%)

## Checks

| ID | Area | What must be true | Result | Proof or reason | Owner |
|----|------|-------------------|--------|-----------------|-------|
| FUN-1 | Function | Every acceptance criterion passes | pass | QA: 8 of 8 pass |  |
| FUN-2 | Function | The full test suite passes | pass | QA: 19 passed, 0 failed |  |
| AI-1 | AI quality | The test set reaches its target, also on the held-back cases | pass | Last round: 26 of 28 known and 13 of 13 held-back cases, target 90% |  |
| AI-2 | AI quality | No case that must always pass fails | pass | Last round: 10 of 10 pass |  |
| AI-3 | AI quality | A person read the outputs that no script can judge | n/a | A script can check every case |  |
| SEC-1 | Security | No password, key or token is in the new code | pass | Script: no key in 372 new lines in 8 files |  |
| SEC-2 | Security | New packages have no known security problem | pass | Script: no package file changed |  |
| SEC-3 | Security | Each new way in checks who is allowed | open | The sample has Python functions and no web pages, so there is nobody to refuse yet. Test it when the endpoints exist | Engineer |
| SEC-4 | Security | Bad input is refused and does no damage | pass | test_s1_missing_fields_named_and_not_submitted, test_sec_broken_file_does_not_stop_the_upload, test_sec_strange_values_are_listed_for_review |  |
| SEC-5 | Security | Personal data is only where the spec allows it | pass | test_nfr_no_tax_id_in_emails_and_events: no tax ID and no client name in either |  |
| LOAD-1 | Load | The expected volume works in the time that the NFRs allow | pass | test_nfr_5000_positions_read_in_30_seconds: 5,000 positions in less than 1 second |  |
| OPS-1 | Operations | When something fails, someone can see it and find the cause | pass | The RM sees each missing field, and the analyst sees "manual parse" or the review list: test_s1_missing_fields_named_and_not_submitted, test_s2_pdf_or_image_flagged_manual_parse |  |
| OPS-2 | Operations | Each KPI and guardrail in "Measurement" is recorded | pass | KPI-1 and KPI-2: test_s3_step_times_stored_once. G-1 and G-2 are in lists that exist today |  |
| OPS-3 | Operations | An alert says when the stop number of the rollout is reached | open | The sample has no monitoring tool. Set an alert for G-1 above 26%, and for each violation of G-2 | Engineer |
| DATA-1 | Data | Each data change runs forward and back without loss | n/a | The sample keeps its data in memory, so there is no database to change |  |
| REL-1 | Release | The feature is off by default, and off means the old behavior | pass | test_switch_off_keeps_the_old_behavior |  |
| REL-2 | Release | The undo steps work | pass | test_switch_off_again_goes_back_to_the_old_behavior: earlier requests stay |  |
| REL-3 | Release | Nothing is left over: debug output, TODO or conflict marks | pass | Script: nothing in 372 new lines in 8 files |  |

## If something goes wrong

| What people see | Likely cause | What to do first |
|-----------------|--------------|------------------|
| A file shows "manual parse" and no positions | The custodian changed its format or a column name | Enter the positions by hand. Send the header line of the file, without client data, to the engineer |
| Compliance rework goes above 26% (G-1) | Analysts do not see the positions that need a review | Turn SMART_INTAKE off. Compare the review lists of the last requests with the proposals |
| RMs do not get a receipt | The mail service refuses the email | Look for the request ID in the queue and tell the RM. Then read the log of the mail service |
