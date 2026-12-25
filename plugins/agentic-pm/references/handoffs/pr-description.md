## What and why

{{One or two sentences: what users can do now, and the KPI it should move.}}

## Changes

| Story | What changed | Commit |
|-------|--------------|--------|
| S-1 | {{change}} | {{short commit}} |

## Tests

- {{Suite}}: {{passed}} passed, {{failed}} failed, at commit {{short commit}}
- Acceptance criteria: {{n}} of {{n}} pass
- Test set: {{the scores from the delivery evidence, which cases still fail, and what we tried and undid. Leave this line out if there is no test set}}

## Company skills

- {{Each skill that the agents followed, and what for, or "None."}}

## Feature switch

{{Name, default, and how to turn it on. The feature is off after a merge.}}

## Risks and known issues

- {{Risk or known issue, and where to look in the code}}

## Production checks

{{The score from production-checks.md, such as "14 of 16 checks pass (87%)"}}

- [ ] {{ID of each open check, what is missing, and who does it. "None open." if there is none}}

## Go-live guide

1. **Before:** {{the open checks above, and anything else that must be ready}}
2. **Turn it on:** {{the steps of "Rollout" in the Product Slice: who first, then who, and when to judge}}
3. **Watch:** {{each KPI and guardrail, where to see it, and the number that stops the rollout}}
4. **Undo:** {{turn the switch off, and anything else that is needed}}

| What people see | Likely cause | What to do first |
|-----------------|--------------|------------------|
| {{from "If something goes wrong" in production-checks.md}} | {{cause}} | {{action}} |

_Built with Agentic-PM. Agents wrote this code. {{Product Lead}} approved the handoff._
