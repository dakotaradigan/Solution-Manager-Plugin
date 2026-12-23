---
artifact: delivery-evidence
feature: onboarding-checklist
written_by: qa-agent
lane: engineer
upstream: [product-slice.md, gate-a-decision.md]
status: handed-off
---

# Delivery evidence: Onboarding checklist

## Build

- Branch: agentic-pm/onboarding-checklist
- Commit: 7c1e9d4a2b
- Feature switch: onboarding_checklist, off by default

## Acceptance results

| Story | Criterion | Result | Evidence |
|-------|-----------|--------|----------|
| S-1 | Panel shows 4 steps on first login | pass | test_checklist_first_login |
| S-1 | Panel hidden when all steps done | pass | test_checklist_hidden_when_done |
| S-2 | Invite sent from checklist | pass | test_invite_from_checklist |

## Test results

- Unit and integration: 42 passed, 0 failed
- Verified at commit 7c1e9d4a2b, with the switch on and off

## Known issues

- None.

## QA verdict

Verdict: READY

## Handoff

- On READY: Gate B (`/agentic-pm:gate-b`).
- On HOLD: back to development-agent with the failed results and known issues.
