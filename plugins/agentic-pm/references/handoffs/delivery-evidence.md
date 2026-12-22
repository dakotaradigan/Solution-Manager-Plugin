---
artifact: delivery-evidence
feature: {{feature-slug}}
written_by: {{development-agent | qa-agent}}
lane: engineer
upstream: [product-slice.md, gate-a-decision.md]
status: {{draft | handed-off}}
---

# Delivery evidence: {{feature name}}

development-agent writes this file with `Verdict: PENDING` and every result `pending`. qa-agent then verifies, fills in each result and sets the verdict.

## Release

- Branch: {{branch, or "n/a: <reason>" when there is no repository}}
- Pull request: {{draft PR link, or "n/a: <reason>"}}
- Merged by: {{"not merged" until a person merges after RELEASE}}

## Acceptance results

One row for every acceptance criterion in the Product Slice.

| Story | Criterion | Result | Evidence |
|-------|-----------|--------|----------|
| S-1 | {{criterion}} | {{pending \| pass \| fail}} | {{test name, screenshot, log, or check performed}} |

## Test results

- {{Suite}}: {{passed}} passed, {{failed}} failed

## Known issues

- {{issue, severity, follow-up, or "None."}}

## Release verdict

Verdict: {{PENDING | RELEASE | HOLD}}

- PENDING: built, not yet verified by qa-agent.
- RELEASE: every result is pass and no test failed. A person merges and releases.
- HOLD: at least one result failed, or a known issue blocks release.

## Handoff

- On PENDING: qa-agent verifies (`/agentic-pm:qa`).
- On RELEASE: a person merges and releases, then analytics-agent measures.
- On HOLD: back to development-agent with the failed results and known issues.
