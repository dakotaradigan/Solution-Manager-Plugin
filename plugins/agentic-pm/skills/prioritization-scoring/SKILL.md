---
name: prioritization-scoring
description: Use when ranking backlog items or comparing options by reach, value, cost and time to market. Gives the formula, the bands, and the rules the Roadmap and Prototype agents follow.
user-invocable: false
---

# Prioritization scoring

Ranks what to build. This is feature prioritization, not model evaluation.

## When to use

- The Roadmap agent ranks the backlog into the Outcome Contract.
- The Prototype agent compares options in the Option Assessment.
- A person asks "what should we build next?"

## Formula

```
Score = Reach x Value x Confidence / (Cost + Time to market)
```

Round to 2 decimals. Sort highest first. The checker (`scripts/check_handoffs.py`) computes every score again.

| Part | Question | How to write it |
|------|----------|-----------------|
| Reach | Of all the users (or requests, orders, teams) that the KPI counts, how many does this touch? | `62% (E-1)` |
| Value | What changes for each one that it touches? | `4 (KPI-1 -2 days)` |
| Confidence | How strong is the evidence for these two? | `0.5` |
| Cost | What does it take to build and run (people, agents, infrastructure)? | `3 (€40k)` |
| Time to market | How soon do users see it, and how soon do we learn if it worked? | `2 (3 wk)` |

## Reach

- Take the number from a finding, and name that finding: `62% (E-1)`.
- `100% (all)` only if nobody that the KPI counts can miss it.
- `10% (guess)` if no finding has the number. Then Confidence is 0.25 at most. Say who can count it.

## Value

Write the KPI, a plus or a minus, and the change in the KPI's own unit (points for a percentage). Use the first KPI in the contract that the item moves. The band says how much of the way from baseline to target that is:

| Band | Part of the way | Example: 9 days, target 6 |
|------|-----------------|---------------------------|
| 1 | under 10%, or no KPI at all | write only `1` |
| 2 | 10% to 25% | `2 (KPI-1 -0.5 days)` |
| 3 | 25% to 50% | `3 (KPI-1 -1 day)` |
| 4 | 50% to 100% | `4 (KPI-1 -2 days)` |
| 5 | all the way | `5 (KPI-1 -3 days)` |

Reach x change is what the KPI does as a whole. 85% of the requests, 3 days faster each, takes 9 days to about 6.5. Compare that with the target.

An item that matters for another goal, such as compliance, scores low here. Do not raise its band. Say so under "Picked feature", so that it can become a feature with its own KPI.

## Confidence

0 to 1, and never higher than the best finding that the item cites: 0.25 for a low finding or a guess, 0.5 for a medium one, 0.75 for a high one, and 1 only when a test or data already showed the effect. No evidence means 0.25 at most.

## The Product Lead's own judgment

A person can know what no file says. Only `/agentic-pm:roadmap` and `/agentic-pm:prototype` write this down, after the Product Lead says it:

- **A number.** `60% (Product Lead)`, `4 (KPI-1 -2 days, Product Lead)` or, for Confidence, `0.5 (Product Lead)`. It needs no finding. It counts for more than a guess and less than data, so Confidence is 0.5 at most.
- **A pick for a reason that no score has,** such as compliance or strategy. `Product Lead's call: <why> (<name>, <YYYY-MM-DD>)`, and the pick needs no close call.

## Cost and Time to market

The first bands are a rough guess. The spec estimates them again, and a person who knows the code confirms them before Gate A. Read the team's own bands under "Scoring bands" in `product/team-context.md`. If there are none, use these. Write the raw number after the band when you have it.

| Band | Cost | Time to market |
|------|------|----------------|
| 1 | under €5k | under 1 wk |
| 2 | €5k to €25k | 1 to 3 wk |
| 3 | €25k to €100k | 3 to 8 wk |
| 4 | €100k to €250k | 2 to 4 months |
| 5 | over €250k | over 4 months |

## Close calls

Bands are rough. When another score is at least 75% of the score of your pick, one band can change the order. Then the score does not decide. Write `Close call: <item>.`, why your pick wins, and what would settle it.

## Rules

- Score shapes the pick, but the Product Lead decides.
- Tech debt competes on the same scale. Its value is the KPI that it unblocks.
- `scripts/roadmap.py` puts the scores of all features in one roadmap: `product/roadmap.md`.
