## What and why

New trial users see a 4-step checklist in a side panel and can invite a teammate from it. It should raise trial-to-paid conversion from 8% to 11%.

## Changes

| Story | What changed | Commit |
|-------|--------------|--------|
| S-1 | The side panel shows 4 steps on first login and hides when all are done | 51d0c7e |
| S-2 | An invite can be sent from the checklist through the Accounts API | 7c1e9d4 |

## Tests

- Unit and integration: 42 passed, 0 failed, at commit 7c1e9d4
- Acceptance criteria: 3 of 3 pass

## Feature switch

`onboarding_checklist`, off by default. Turn it on for 50% of new trials first. The feature is off after a merge.

## Risks and known issues

- The invite step needs the Accounts invite API. See `web/checklist/invite.ts`.

## Production checks

15 of 15 checks pass (100%). None open.

## Go-live guide

1. **Before:** nothing is open.
2. **Turn it on:** turn `onboarding_checklist` on for 50% of new trials. After 6 weeks, turn it on for all if invites are above 38%.
3. **Watch:** invites by day 3 (`onboarding.step_completed`), trial-to-paid conversion, and day-1 tickets. Above 4 tickets per 100 trials, stop.
4. **Undo:** turn the switch off. The table `onboarding_progress` can stay.

| What people see | Likely cause | What to do first |
|-----------------|--------------|------------------|
| The invite step shows "We could not send the invite" | The Accounts API is down or refuses the address | Look for the reason in the log. The user can invite from the team page |
| Support gets more day-1 tickets | A step is not clear, or the panel covers something | Turn the switch off, and read the tickets |

_Built with Agentic-PM. Agents wrote this code. Product Lead (sample) approved the handoff._
