---
name: design-decisions
description: Use when comparing options (prototype-agent) or making a design choice inside a Product Slice (spec-design-agent). Gives the tradeoff dimensions and a short decision-record format.
user-invocable: false
---

# Design decisions

How to compare real options and write down why one won.

## Options

- 2 to 4 options, each concrete enough to build or test. "Do it right" is not an option.
- Include the cheapest credible option, even if it looks weak. It sets the floor.
- Every option has cons. If you cannot name one, you have not looked hard enough.

## Tradeoff dimensions

| Dimension | Question |
|-----------|----------|
| Reach | Which share of the users does it touch? |
| Value | Which KPI does it move, and by how much? |
| Cost | Build and run cost (people, agents, infrastructure) |
| Time to market | When do users see it, and when do we learn if it works? |
| Complexity | How hard is it to build and to operate? |
| Reversibility | How hard is it to undo or change later? Often underweighted. |
| Risk | What could go wrong, and how bad is it? |

Reach, Value, Cost and Time to market are scored by the `prioritization-scoring` skill, so options compare with the backlog.

## Decision record (inside the slice's Design section)

```
Decision D-n: <title>
Options: <A>, <B>, <C>
Chosen: <A>
Why: <the dimensions that decided it>
Consequences: <what this commits us to, what it rules out>
```

## Rules

- Present tradeoffs; the person who owns the lane decides.
- Name reversibility for every option.
- Point to evidence (E-n) or prototype results (O-n) for every claim of value.
