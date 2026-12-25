---
artifact: delivery-evidence
feature: {{feature-slug}}
written_by: {{development-agent | qa-agent}}
lane: engineer
upstream: [product-slice.md, gate-a-decision.md]
company_skills: []
status: {{draft | handed-off}}
---

# Delivery evidence: {{feature name}}

development-agent writes this file with `Verdict: PENDING` and every result `pending`. qa-agent then verifies, fills in each result and sets the verdict.

## Build

- Branch: {{local branch, or "n/a: <reason>" when there is no repository}}
- Commit: {{the commit these results belong to, or "n/a: <reason>"}}
- Feature switch: {{name and default, for example "SMART_INTAKE, off by default", or "n/a: <reason>"}}
- Run a case: {{the command that runs one test case, with the input as the next argument, or "n/a: no test set"}}

## Acceptance results

One row for every acceptance criterion in the Product Slice.

| Story | Criterion | Result | Evidence |
|-------|-----------|--------|----------|
| S-1 | {{criterion}} | {{pending \| pass \| fail}} | {{test name, screenshot, log, or check performed}} |

## Test results

- {{Suite}}: {{passed}} passed, {{failed}} failed
- Test set: {{n of n known cases, n of n held-back cases, after n rounds, or "n/a: no test set"}}

## Known issues

- {{issue, severity, follow-up, or "None."}}

## QA verdict

Verdict: {{PENDING | READY | HOLD}}

- PENDING: built, not yet verified by qa-agent.
- READY: every result is pass, no test failed, and no production check is open for an agent. The Product Lead decides at Gate B.
- HOLD: at least one result failed, or a known issue blocks the handoff.

## Handoff

- On PENDING: qa-agent verifies (`/agentic-pm:qa`).
- On READY: Gate B (`/agentic-pm:gate-b`).
- On HOLD: back to development-agent with the failed results and known issues.
