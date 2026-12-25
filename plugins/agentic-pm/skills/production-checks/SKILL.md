---
name: production-checks
description: Use when building or verifying a feature that goes to production. Lists the checks for function, AI quality, security, load, operations, data and release, how to prove each one, and how the score works.
user-invocable: false
---

# Production checks

Engineers should only have to review and push. So the build passes these checks before they see it. `${CLAUDE_PLUGIN_ROOT}/scripts/production_checks.py` makes `production-checks.md` from this list, does the checks marked "script", and counts the score, such as "15 of 16 checks pass (94%)".

## The checks

| ID | Area | What must be true | How to prove it |
|----|------|-------------------|-----------------|
| FUN-1 | Function | Every acceptance criterion passes | script |
| FUN-2 | Function | The full test suite passes | script |
| AI-1 | AI quality | The test set reaches its target, also on the held-back cases | script |
| AI-2 | AI quality | No case that must always pass fails | script |
| AI-3 | AI quality | A person read the outputs that no script can judge | script |
| SEC-1 | Security | No password, key or token is in the new code | script |
| SEC-2 | Security | New packages have no known security problem | The script passes this if no package changed. Else run the team's audit, such as `npm audit` or `pip-audit` |
| SEC-3 | Security | Each new way in checks who is allowed | A test for each new page, endpoint or job, with a user who is not allowed |
| SEC-4 | Security | Bad input is refused and does no damage | Tests with empty, very long, wrong and harmful input, such as code in a text field or a path in a file name |
| SEC-5 | Security | Personal data is only where the spec allows it | Search the logs, events, emails and test data for it after a run. Compare with "Privacy and security" |
| LOAD-1 | Load | The expected volume works in the time that the NFRs allow | A run with made-up data at that volume. Write the volume and the time |
| OPS-1 | Operations | When something fails, someone can see it and find the cause | Make it fail, and read what the log or the screen says |
| OPS-2 | Operations | Each KPI and guardrail in "Measurement" is recorded | Make each event happen, and look at the record |
| OPS-3 | Operations | An alert says when the stop number of the rollout is reached | The alert's rule in the code or the monitoring tool |
| DATA-1 | Data | Each data change runs forward and back without loss | Run both on made-up data, and compare before and after |
| REL-1 | Release | The feature is off by default, and off means the old behavior | A test with the switch off |
| REL-2 | Release | The undo steps work | Turn the feature on, use it, and turn it off again |
| REL-3 | Release | Nothing is left over: debug output, TODO or conflict marks | script |

## Before you build (development-agent)

Read the list first. It is much cheaper to build a check in than to add it later. Write the tests that prove it in the same commit as the story.

## Fill it in (qa-agent)

1. Run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/production_checks.py product/features/<slug> <repository>`. It writes the file. Every check that nobody did is `open`.
2. Do each open check yourself. Write in its row:
   - `pass` with the proof: the test name, or the command and what it showed. "Looks good" is not a proof.
   - `open` with the reason and an owner, when it fails or when you cannot do it. **A check that you cannot run is open, never passed.** The owner is `development-agent` if an agent can fix it. Else it is the person who can: Engineer, Architect or Product Lead.
   - `n/a` with the reason, when the feature has nothing to check, such as no data change. It does not count in the score.
3. A company skill asks for more? Add a row with a new ID.
4. Fill in "If something goes wrong": 2 to 5 failures that can really happen after the go-live. What people see, the likely cause, and what to do first.
5. Run the script again. It checks its own rows again, looks up each test that you name, and counts.

An open check that belongs to an agent is a HOLD. Open checks that need a person or the real environment go to Gate B and to the engineers.

Do not change a row that the script fills in: it writes over it. If it finds a password that is made up, such as one in a test, put the word `fake` or `example` in it.
