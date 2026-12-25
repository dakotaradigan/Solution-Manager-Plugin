# Production checks: onboarding-checklist

## Build

- Commit: 7c1e9d4a2b
- Score: 15 of 15 checks pass (100%)

## Checks

| ID | Area | What must be true | Result | Proof or reason | Owner |
|----|------|-------------------|--------|-----------------|-------|
| FUN-1 | Function | Every acceptance criterion passes | pass | QA: 3 of 3 pass |  |
| FUN-2 | Function | The full test suite passes | pass | QA: 42 passed, 0 failed |  |
| AI-1 | AI quality | The test set reaches its target, also on the held-back cases | n/a | The spec needs no test set |  |
| AI-2 | AI quality | No case that must always pass fails | n/a | The spec needs no test set |  |
| AI-3 | AI quality | A person read the outputs that no script can judge | n/a | The spec needs no test set |  |
| SEC-1 | Security | No password, key or token is in the new code | pass | Script: no key in 412 new lines in 9 files |  |
| SEC-2 | Security | New packages have no known security problem | pass | Script: no package file changed |  |
| SEC-3 | Security | Each new way in checks who is allowed | pass | test_progress_of_another_user_is_refused |  |
| SEC-4 | Security | Bad input is refused and does no damage | pass | test_invite_refuses_wrong_and_long_addresses |  |
| SEC-5 | Security | Personal data is only where the spec allows it | pass | test_event_holds_no_email |  |
| LOAD-1 | Load | The expected volume works in the time that the NFRs allow | pass | 1,000 first logins with made-up users: the panel renders in 120 ms at p95 |  |
| OPS-1 | Operations | When something fails, someone can see it and find the cause | pass | test_failed_invite_shows_a_message_and_logs_the_reason |  |
| OPS-2 | Operations | Each KPI and guardrail in "Measurement" is recorded | pass | test_step_completed_is_recorded_once. The other two exist today |  |
| OPS-3 | Operations | An alert says when the stop number of the rollout is reached | pass | The monitor "day-1 tickets above 4 per 100 trials" in `monitors/checklist.yml` |  |
| DATA-1 | Data | Each data change runs forward and back without loss | pass | `migrate up` and `migrate down` on made-up data: the other tables stay the same |  |
| REL-1 | Release | The feature is off by default, and off means the old behavior | pass | test_no_panel_when_the_switch_is_off |  |
| REL-2 | Release | The undo steps work | pass | test_switch_off_again_hides_the_panel |  |
| REL-3 | Release | Nothing is left over: debug output, TODO or conflict marks | pass | Script: nothing in 412 new lines in 9 files |  |

## If something goes wrong

| What people see | Likely cause | What to do first |
|-----------------|--------------|------------------|
| The invite step shows "We could not send the invite" | The Accounts API is down or refuses the address | Look for the reason in the log. The user can invite from the team page |
| Support gets more day-1 tickets | A step is not clear, or the panel covers something | Turn the switch off when it goes above 4 per 100 trials. Read the tickets |
