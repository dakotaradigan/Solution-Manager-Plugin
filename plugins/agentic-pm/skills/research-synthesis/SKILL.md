---
name: research-synthesis
description: Use when turning raw inputs (interviews, surveys, workshop notes, support tickets, analytics exports, goals, web pages) into the findings of an Evidence Pack. Gives the source types, ID rules and confidence rules.
user-invocable: false
---

# Research synthesis

How research-agent turns messy sources into traceable findings.

## Source types

Tag every source with one type. These match the funnel's "Sources: sense" column.

| Type | Examples |
|------|----------|
| goals | Strategy docs, OKRs, initiative briefs |
| market | Competitor pages, prices, reviews, analyst reports, win/loss debriefs |
| customers | Interviews, surveys, support tickets, sales call notes, requests |
| development | Tech-debt lists, incident reviews, platform ideas, codebase discovery |
| analytics | Funnels, usage exports, drop-off reports |
| product-metrics | `metrics-baseline.md`, exports of product numbers |

## IDs

- Each input file or web page is one source: `SRC-1`, `SRC-2` ... in the Sources table, with the Location that `sources.py` printed. For a copy, that is `sources/report.pdf.txt (from research/report.pdf)`.
- Each finding is `**E-n**`, one distinct point, with the `SRC-n` IDs behind it.
- A finding never cites a source that is not in the table.

## Proof

Under each finding, give one proof or more from every source that it cites. The checker looks each one up.

- **Words:** `  - Proof: SRC-1 "I submit a request, get asked for the tax ID."` Copy the exact words, 3 or more.
- **Numbers from a CSV file:** `  - Proof: SRC-6 median(days where type = standard) = 9`. Do not count by hand. Compute it:
  `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/facts.py <file.csv> "median(days where type = standard)"`
  You can use count, share, mean and median.

Every number in a finding must be in one of its proofs.

## Confidence

| Level | When |
|-------|------|
| high | Measured data (type analytics or product-metrics), or 3+ independent sources agree |
| medium | 2 sources agree, or 1 strong source (a large survey, a workshop) |
| low | 1 anecdote, or sources disagree |

Count people, not files. An interview, a survey and a workshop with the same team are one source.
The level limits the scoring confidence later: low 0.25, medium 0.5, high up to 1.

## Rules

- Every finding traces to a source. Do not invent data.
- A company's own page proves what that company says, not that it is true. Write "Acme says ...", and look for a second source.
- Write down each clear need, also one that only a small group has, such as compliance. If you leave one out, say so under "Gaps and open questions".
- Keep verbatim quotes short, and mark them as quotes.
- Contradictions between segments are findings. Write them down, do not average them away.
- Survey numbers go into the finding with the sample size ("31 respondents, 68% ...").
- A gap is not a finding. Gaps go under "Gaps and open questions".
- Fill "Signals by source type" for all six types. Write "No new data this cycle" where there is none.
