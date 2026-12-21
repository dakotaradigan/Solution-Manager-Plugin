---
artifact: delivery-evidence
feature: {{feature-slug}}
written_by: qa-agent
lane: engineer
upstream: [product-slice.md]
status: {{draft | handed-off}}
---

# Delivery evidence: {{feature name}}

## Release

- Branch: {{branch}}
- Pull request: {{link}}
- Merged by: {{human name, or "not merged"}}

## Acceptance results

| Story | Criterion | Result | Evidence |
|-------|-----------|--------|----------|
| S-1 | {{criterion}} | {{pass \| fail}} | {{test name, screenshot, log}} |

## Test results

- {{Suite}}: {{passed}} passed, {{failed}} failed

## Known issues

- {{issue, severity, follow-up}}

## Release verdict

Verdict: {{RELEASE | HOLD}}

## Handoff

- Next agent: analytics-agent
- Decision this evidence supports: Release, then Gate B
