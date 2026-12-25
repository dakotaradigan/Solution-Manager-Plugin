---
artifact: engineering-handoff
feature: {{feature-slug}}
written_by: agent
lane: engineer
upstream: [gate-b-decision.md, delivery-evidence.md]
status: {{waiting | answered}}
---

# Engineering handoff: {{feature name}}

The finished branch, for engineers. Agentic-PM stops here: an engineer pushes, reviews, merges and goes live.

## Take the branch

- Repository: {{path or link, or "n/a: <reason>"}}
- Branch: {{same as in the delivery evidence}}
- Commit: {{same as in the delivery evidence}}
- Base: {{default branch and commit}}
- Bundle: {{handoff/<feature-slug>.bundle, or "n/a: <reason>"}}

## Steps for the engineer

1. On another computer, get the branch from the bundle: `{{git fetch command}}`
2. Push it, from the repository: `{{git push command}}`
3. Open the PR with the text in `handoff/pr-description.md`: `{{gh pr create command with a real title, or the team's way}}`
4. Let the company's checks run, then review.
5. Merge and go live your own way. The feature switch stays off until you turn it on.

## Open items

- {{What the agents could not check or fix, or "None."}}

## Engineers' answer

Answer: {{PENDING | MERGED | CHANGES}}

- Name: {{engineer's name, or "pending"}}
- Date: {{YYYY-MM-DD, or "pending"}}
- Live since: {{the day when users got it, YYYY-MM-DD. "pending" while the switch is off, "never" if nobody will turn it on}}

## Comments from engineers

- {{For CHANGES: what they asked for. Else "None."}}

## Handoff

- On MERGED: the feature stays open until its result is known. "Live since" plus "Judge after" in the Product Slice is the day to run `/agentic-pm:analytics`.
- On CHANGES: development-agent changes what is listed above, on the same branch. Then QA and Gate B again.
