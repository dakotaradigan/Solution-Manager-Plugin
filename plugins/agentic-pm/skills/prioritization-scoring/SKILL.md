---
name: prioritization-scoring
description: Use when ranking backlog items or comparing options by cost, time to market and value. Gives the scoring bands, the formula, and the rules the Roadmap and Prototype agents follow.
user-invocable: false
---

# Prioritization scoring

Ranks candidates in the funnel. This is feature prioritization, not model evaluation.

## When to use

- The Roadmap agent ranks the backlog into the Outcome Contract.
- The Prototype agent compares options in the Option Assessment.
- A person asks "what should we build next?"

## The three criteria

| Criterion | Question | Band 1 | Band 5 |
|-----------|----------|--------|--------|
| Cost | What does it take to build and run (people, agents, infrastructure)? | Very low | Very high |
| Time to market | How soon do users see it, and how soon do we learn if it worked? | Days | Quarters |
| Value | Expected move in the KPIs (conversion, LTV, churn, strategic fit) | Barely moves a KPI | Moves the main KPI a lot |

Confidence (0 to 1) says how strong the evidence behind the Value band is. It cannot be higher than the best finding that the item cites: 0.25 for a low finding or a guess, 0.5 for a medium one, 0.75 for a high one, and 1 only when a test or data already showed the effect.

## Formula

```
Score = Value x Confidence / (Cost + Time to market)
```

Round to 2 decimals. Sort highest first. The eval checker (`scripts/check_handoffs.py`) recomputes every score and fails a table that does not match.

## Units

Bands keep teams of any domain comparable. Write the raw number after the band when you have it, for example `3 (€40k)` or `2 (3 wk)`. The checker reads the leading band number. A team can set its own band edges under "Scoring bands" in its team context. Read `product/team-context.md` first. If it does not exist or has no filled-in bands, read `${CLAUDE_PLUGIN_ROOT}/references/team-context.md`. If neither has bands, use the defaults below: Cost in € and Time to market in weeks.

| Band | Cost (default) | Time to market (default) |
|------|----------------|--------------------------|
| 1 | under €5k | under 1 wk |
| 2 | €5k to €25k | 1 to 3 wk |
| 3 | €25k to €100k | 3 to 8 wk |
| 4 | €100k to €250k | 2 to 4 months |
| 5 | over €250k | over 4 months |

## Rules

- Every scored item cites evidence IDs (E-n) from the Evidence Pack. No evidence means Confidence of 0.25 at most.
- Score shapes the pick, but the Product Lead decides. If the pick is not rank 1, write why in "Picked feature".
- Tech debt competes on the same scale. Its value is the KPI it unblocks or protects.
