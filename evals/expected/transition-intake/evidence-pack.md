---
artifact: evidence-pack
feature: transition-intake
written_by: research-agent
lane: product-lead
upstream: []
status: handed-off
---

# Evidence Pack: Slow transition proposals

## Question

Why do transition proposals take weeks, and what costs us the most?

## Sources

| ID | Type | Location | Date |
|----|------|----------|------|
| SRC-1 | customers | sample-data/research/interview-notes-rm-a.md | 2026-02-15 |
| SRC-2 | customers | sample-data/research/interview-notes-transition-analyst-b.md | 2026-02-17 |
| SRC-3 | customers | sample-data/research/interview-notes-pm-cio-c.md | 2026-02-19 |
| SRC-4 | customers | sample-data/research/survey-responses-transition-workflow.md | 2026-02-20 |
| SRC-5 | customers | sample-data/research/workshop-notes-transition-workflow.md | 2026-02-21 |

## Findings

- **E-1** Slow turnaround loses prospects. One RM loses 2 to 3 prospects a quarter, a competitor turns proposals in 48 hours, and turnaround scores 1.9 of 5 (31 respondents). Sources: SRC-1, SRC-3, SRC-4. Confidence: high.
- **E-2** Intake has no standard. Requests arrive by email, Slack and in person, holdings come as CSV, PDF or screenshots, and missing fields cause 2 to 3 rounds of back-and-forth. Sources: SRC-1, SRC-2, SRC-5. Confidence: high.
- **E-3** The analyst spends the first day of each transition cleaning data, and security mapping fails for about 10% of positions. Sources: SRC-2, SRC-4, SRC-5. Confidence: high.
- **E-4** Wash-sale checks across household accounts are manual, take a day per household, and are seen as a compliance risk. Sources: SRC-2, SRC-3, SRC-4, SRC-5. Confidence: high.
- **E-5** RMs cannot see request status and chase the analyst on Slack. Sources: SRC-1, SRC-4, SRC-5. Confidence: medium.
- **E-6** Portfolio managers want tax impact and tracking error on one curve, and clients want interactive proposals instead of static PDFs. Sources: SRC-1, SRC-3, SRC-4. Confidence: medium.
- **E-7** The 47-tab Excel model has no version control and one person runs it, so capacity is fixed. Sources: SRC-2, SRC-3, SRC-4. Confidence: high.
- **E-8** Speed and completeness pull against each other: RMs want 48-hour turnaround, analysts want correct data before modeling. Sources: SRC-5. Confidence: medium.

## Signals by source type

| Source type | What it says |
|-------------|--------------|
| Goals & initiatives | No new data this cycle. Direct indexing mandates are growing (SRC-3). |
| Market research | No new data this cycle. Interviews mention a 48-hour competitor turnaround. |
| Customers | Intake, turnaround and status visibility dominate. NPS is -71. |
| Development | No new data this cycle. The Excel model is the only system. |
| Analytics | No new data this cycle. No data on past transition outcomes. |
| Product metrics | No new data this cycle. |

## Gaps and open questions

- [COVERAGE GAP] No input from clients or prospects. Interview 3 lost prospects.
- We have no measured baseline for median turnaround. Pull request and proposal dates from email for the last 2 quarters.
- No cost data for building intake or ingestion. Ask the tech lead for a rough estimate.

## Handoff

- Next agent: roadmap-agent
- Decision this pack supports: Priorities
