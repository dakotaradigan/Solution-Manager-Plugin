---
artifact: delivery-evidence
feature: onboarding-checklist
written_by: qa-agent
lane: engineer
upstream: [product-slice.md, gate-a-decision.md]
status: handed-off
---

# Delivery evidence: Onboarding checklist

## Release

- Branch: feat/onboarding-checklist
- Pull request: https://example.com/pr/101
- Merged by: Engineer (sample)

## Acceptance results

| Story | Criterion | Result | Evidence |
|-------|-----------|--------|----------|
| S-1 | Panel shows 4 steps on first login | pass | test_checklist_first_login |
| S-1 | Panel hidden when all steps done | pass | test_checklist_hidden_when_done |
| S-2 | Invite sent from checklist | pass | test_invite_from_checklist |

## Test results

- Unit and integration: 42 passed, 0 failed

## Known issues

- None.

## Release verdict

Verdict: RELEASE

## Handoff

- On RELEASE (every result is pass): a human releases, then analytics-agent measures.
- On HOLD: back to development-agent with the failed results and known issues.
