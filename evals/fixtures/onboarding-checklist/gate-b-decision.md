---
artifact: gate-b-decision
feature: onboarding-checklist
written_by: human
lane: product-lead
upstream: [delivery-evidence.md, outcome-contract.md]
status: decided
---

# Gate B decision record: Onboarding checklist

## Decision

Decision: HAND-OFF

## What engineers would get

- Build: branch `agentic-pm/onboarding-checklist` at commit 7c1e9d4a2b, behind the switch `onboarding_checklist` (off by default)
- Results: 3 of 3 acceptance criteria pass, 42 tests passed, 0 failed, 15 of 15 production checks pass
- Open items: None.

## Rationale

I tried the checklist on a test trial. The first step is clear and the invite works. It is what we approved at Gate A.

## What to change

- None.

## Decided by

- Name: Product Lead (sample)
- Date: 2026-12-08

## Handoff

- On HAND-OFF: `/agentic-pm:handoff` packs the branch and writes the PR text for engineers.
- On ANOTHER-ROUND: development-agent changes what is listed above, on the same branch. Then QA and Gate B again.
- On PIVOT: the next cycle starts at research in `product/features/onboarding-checklist-2/`, with this file as a source.
- On STOP: the feature closes. The learnings go to "Sources waiting for research" in `product/funnel.md`.
