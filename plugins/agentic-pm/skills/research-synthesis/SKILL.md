---
name: research-synthesis
description: Use when turning raw inputs (interviews, surveys, workshop notes, support tickets, analytics exports, goals, tech-debt notes) into the findings of an Evidence Pack. Gives the source types, ID rules and confidence rules.
user-invocable: false
---

# Research synthesis

How research-agent turns messy sources into traceable findings.

## Source types

Tag every source with one type. These match the funnel's "Sources: sense" column.

| Type | Examples |
|------|----------|
| goals | Strategy docs, OKRs, initiative briefs |
| market | Competitor notes, pricing pages, analyst reports, win/loss debriefs |
| customers | Interviews, surveys, support tickets, sales call notes, requests |
| development | Tech-debt lists, incident reviews, platform ideas, codebase discovery |
| analytics | Funnels, usage exports, drop-off reports |
| product-metrics | `metrics-baseline.md`, exports of product numbers |

## IDs

- Each input file or link is one source: `SRC-1`, `SRC-2` ... in the Sources table, with its real path.
- Each finding is `**E-n**`, one distinct point, with the `SRC-n` IDs behind it.
- A finding never cites a source that is not in the table.

## Confidence

| Level | When |
|-------|------|
| high | Measured data, or 3+ independent sources agree |
| medium | 2 sources agree, or 1 strong source (a large survey, a clean metric) |
| low | 1 anecdote, or sources disagree |

The Roadmap agent turns these into scoring confidence: high ≈ 0.75–1.0, medium ≈ 0.5, low ≈ 0.25.

## Rules

- Every finding traces to a source. Do not invent data.
- Keep verbatim quotes short, and mark them as quotes.
- Contradictions between segments are findings. Write them down, do not average them away.
- Survey numbers go into the finding with the sample size ("31 respondents, 68% ...").
- A gap is not a finding. Gaps go under "Gaps and open questions".
- Fill "Signals by source type" for all six types. Write "No new data this cycle" where there is none.
