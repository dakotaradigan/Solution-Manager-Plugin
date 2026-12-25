---
artifact: engineering-handoff
feature: onboarding-checklist
written_by: agent
lane: engineer
upstream: [gate-b-decision.md, delivery-evidence.md]
status: answered
---

# Engineering handoff: Onboarding checklist

The finished branch, for engineers. Agentic-PM stops here: an engineer pushes, reviews, merges and goes live.

## Take the branch

- Repository: https://example.com/planner/web.git
- Branch: agentic-pm/onboarding-checklist
- Commit: 7c1e9d4a2b
- Base: main at 90ab12cd34
- Bundle: handoff/onboarding-checklist.bundle

## Steps for the engineer

1. On another computer, get the branch from the bundle: `git fetch onboarding-checklist.bundle agentic-pm/onboarding-checklist:agentic-pm/onboarding-checklist`
2. Push it: `git push -u origin agentic-pm/onboarding-checklist`
3. Open the PR with the text in `handoff/pr-description.md`: `gh pr create --base main --head agentic-pm/onboarding-checklist --title "Onboarding checklist for new trials" --body-file pr-description.md`
4. Let the company's checks run, then review.
5. Merge and go live your own way. The feature switch stays off until you turn it on.

## Open items

- None.

## Engineers' answer

Answer: MERGED

- Name: Engineer (sample)
- Date: 2026-12-11
- Live since: 2026-12-14

## Comments from engineers

- None.

## Handoff

- On MERGED: the feature stays open until its result is known. "Live since" plus "Judge after" in the Product Slice is the day to run `/agentic-pm:analytics`.
- On CHANGES: development-agent changes what is listed above, on the same branch. Then QA and Gate B again.
