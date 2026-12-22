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

| ID | Type | Location | Date |
|----|------|----------|------|
| SRC-1 | goals | goals/2027-h1.md | 2026-11-02 |
| SRC-2 | customers | research/interviews-trial-users.md | 2026-11-20 |
| SRC-3 | analytics | metrics/trial-funnel.csv | 2026-12-01 |
| SRC-4 | development | discovery/tech-debt.md | 2026-11-28 |

## Findings

- **E-1** 62% of trial users never invite a teammate, and those users convert at 2%. Sources: SRC-3. Confidence: high.
- **E-2** Interviewees did not know which first steps mattered. Sources: SRC-2. Confidence: medium.
- **E-3** CSV import fails on files over 5 MB, which blocks larger teams. Sources: SRC-2, SRC-4. Confidence: medium.

## Signals by source type

| Source type | What it says |
|-------------|--------------|
| Goals & initiatives | H1 goal: trial-to-paid conversion from 8% to 11%. |
| Market research | No new data this cycle. |
| Customers | Users want a clear "what to do first" path. |
| Development | CSV import is fragile above 5 MB. |
| Analytics | Teammate invite is the strongest predictor of conversion. |
| Product metrics | Last release did not move activation. |

## Gaps and open questions

- We have no data on mobile trial users. Add a mobile cohort to the next funnel pull.

## Handoff

- Next agent: roadmap-agent
- Decision this pack supports: Priorities
