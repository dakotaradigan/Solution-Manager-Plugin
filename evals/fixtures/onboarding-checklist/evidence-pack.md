---
artifact: evidence-pack
feature: onboarding-checklist
written_by: research-agent
lane: product-lead
upstream: []
status: handed-off
---

# Evidence Pack: Trial drop-off in the first week

## Question

Why do trial users of the team planner app drop off before day 7?

## Sources

Inputs: `sources/`

| ID | Type | Location | Date |
|----|------|----------|------|
| SRC-1 | goals | sources/goals-2027-h1.md | 2026-11-02 |
| SRC-2 | customers | sources/interviews-trial-users.md | 2026-11-20 |
| SRC-3 | analytics | sources/trial-segments.csv | 2026-12-01 |
| SRC-4 | development | sources/tech-debt.md | 2026-11-28 |

## Findings

- **E-1** 62% of trial users never invite a teammate, and those users convert at 2%. All trials convert at 8%, and 38% invite someone by day 3. Sources: SRC-3. Confidence: high.
  - Proof: SRC-3 mean(share_pct where segment = never invited a teammate) = 62%
  - Proof: SRC-3 mean(paid_pct where segment = never invited a teammate) = 2%
  - Proof: SRC-3 mean(paid_pct where segment = all trials) = 8.0%
  - Proof: SRC-3 mean(share_pct where segment = invited a teammate by day 3) = 38%
- **E-2** New users do not know which first steps matter. Sources: SRC-2. Confidence: medium.
  - Proof: SRC-2 "I did not know which of these things I had to do first."
- **E-3** CSV import fails on files over 5 MB, which blocks larger teams. Sources: SRC-2, SRC-4. Confidence: medium.
  - Proof: SRC-2 "The import just stopped, no message."
  - Proof: SRC-4 "Import fails on files over 5 MB"

## Signals by source type

| Source type | What it says |
|-------------|--------------|
| Goals & initiatives | H1 goal: trial-to-paid conversion from 8% to 11%. |
| Market research | No new data this cycle. |
| Customers | New users want to know what to do first. |
| Development | CSV import is fragile above 5 MB. |
| Analytics | Trials that invite a teammate convert at 17.7%, the others at 2%. |
| Product metrics | No new data this cycle. |

## Gaps and open questions

- We have no data on mobile trial users. Add a mobile cohort to the next funnel pull.

## Handoff

- Next agent: roadmap-agent
- Decision this pack supports: Priorities
