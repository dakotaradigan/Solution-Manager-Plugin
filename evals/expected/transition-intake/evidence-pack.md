---
artifact: evidence-pack
feature: transition-intake
written_by: research-agent
lane: product-lead
upstream: []
company_skills: []
status: handed-off
---

# Evidence Pack: Slow transition proposals

## Question

Why do transition proposals take so long, and what costs us the most?

## Sources

Inputs: `sample-data/research/`

| ID | Type | Location | Date |
|----|------|----------|------|
| SRC-1 | customers | sample-data/research/interview-notes-rm-a.md | 2026-02-15 |
| SRC-2 | customers | sample-data/research/interview-notes-transition-analyst-b.md | 2026-02-17 |
| SRC-3 | customers | sample-data/research/interview-notes-pm-cio-c.md | 2026-02-19 |
| SRC-4 | customers | sample-data/research/survey-responses-transition-workflow.md | 2026-02-20 |
| SRC-5 | customers | sample-data/research/workshop-notes-transition-workflow.md | 2026-02-21 |
| SRC-6 | analytics | sample-data/research/request-log-2025-11-to-2026-01.csv | 2026-01-31 |

## Findings

- **E-1** A standard proposal takes a median of 9 working days, and slow ones lose clients: lost requests took 14 days, won requests 9. One RM loses 2 to 3 prospects a quarter. Sources: SRC-1, SRC-6. Confidence: high.
  - Proof: SRC-6 median(days_to_proposal where complexity = standard) = 9
  - Proof: SRC-6 median(days_to_proposal where outcome = lost) = 14
  - Proof: SRC-6 median(days_to_proposal where outcome = won) = 9
  - Proof: SRC-1 "Loses 2-3 prospects per quarter because transition proposals take too long"
- **E-2** Requests arrive incomplete. A standard request waits a median of 4 working days for missing information, and 85% of them need at least one round of questions. Standard requests with no questions took 6 days to a proposal, the others 9. Sources: SRC-1, SRC-5, SRC-6. Confidence: high.
  - Proof: SRC-6 median(days_to_complete_info where complexity = standard) = 4
  - Proof: SRC-6 share(question_rounds >= 1 where complexity = standard) = 85%
  - Proof: SRC-6 median(days_to_proposal where complexity = standard and question_rounds = 0) = 6
  - Proof: SRC-6 median(days_to_proposal where complexity = standard and question_rounds >= 1) = 9
  - Proof: SRC-1 "I submit a request, get asked for the tax ID. Then the cost basis. Then the account type. Why can't we just have a form?"
  - Proof: SRC-5 "Missing information triggers 2-3 rounds of back-and-forth before modeling can start"
- **E-3** The analysts lose the first day of each transition to data cleaning, and about 10% of positions do not map to the security master. Sources: SRC-2, SRC-5. Confidence: medium.
  - Proof: SRC-2 "I spend the first day just getting the data into a usable format."
  - Proof: SRC-5 "Security mapping to internal master fails for ~10% of positions"
- **E-4** Two file formats cover half of the requests: Schwab CSV (33%) and Fidelity pipe-delimited (17%). 70% of standard requests come as a data file, and the others as a PDF or a picture. Sources: SRC-5, SRC-6. Confidence: high.
  - Proof: SRC-6 share(custodian = Schwab and file_format = csv) = 33%
  - Proof: SRC-6 share(custodian = Fidelity and file_format = pipe-delimited) = 17%
  - Proof: SRC-6 share(file_format != pdf and file_format != image where complexity = standard) = 70%
  - Proof: SRC-5 "Schwab CSV, Fidelity pipe-delimited, Pershing DTCC, BNY XML"
- **E-5** Cost basis is missing in 28% of requests: 9% for Schwab and 50% for Fidelity. Sources: SRC-2, SRC-6. Confidence: high.
  - Proof: SRC-6 share(cost_basis_missing = yes) = 28%
  - Proof: SRC-6 share(cost_basis_missing = yes where custodian = Schwab) = 9%
  - Proof: SRC-6 share(cost_basis_missing = yes where custodian = Fidelity) = 50%
  - Proof: SRC-2 "When cost basis is missing, I have to call the custodian or ask the RM to get it from the client."
- **E-6** Compliance reviews a proposal after it is built, and 26% are reworked (15% of standard requests). In the log, rework does not make a standard request slower: 9 days with and without it. Sources: SRC-3, SRC-4, SRC-6. Confidence: high.
  - Proof: SRC-6 share(compliance_rework = yes) = 26%
  - Proof: SRC-6 share(compliance_rework = yes where complexity = standard) = 15%
  - Proof: SRC-6 median(days_to_proposal where complexity = standard and compliance_rework = yes) = 9
  - Proof: SRC-6 median(days_to_proposal where complexity = standard and compliance_rework = no) = 9
  - Proof: SRC-3 "If there's a restriction violation, we have to rework the whole thing."
  - Proof: SRC-4 "We review the proposal after it's been built."
- **E-7** Wash-sale checks across the accounts of a household are manual, take about a day, and are a compliance risk. Sources: SRC-2, SRC-3, SRC-4. Confidence: high.
  - Proof: SRC-2 "It takes about a day per household."
  - Proof: SRC-3 "If we trigger a wash sale across a household because the transition analyst didn't check the IRA, that's a compliance issue"
  - Proof: SRC-4 "Wash sale monitoring across households is a regulatory risk."
- **E-8** RMs cannot see the status of a request, so they ask the analyst again and again. Sources: SRC-1, SRC-4. Confidence: medium.
  - Proof: SRC-1 "I just ping Raj on Slack every few days and ask if it's done"
  - Proof: SRC-4 "I have no idea where my requests are."
- **E-9** Portfolio managers want tax impact and tracking error in one view, and prospects expect more than a static PDF. Sources: SRC-1, SRC-3. Confidence: medium.
  - Proof: SRC-1 "One prospect told me their other manager showed them a tool where they could drag a slider"
  - Proof: SRC-3 "I need both numbers, together, on a curve I can evaluate."
- **E-10** One analyst runs one Excel workbook with 47 tabs and no version control, so capacity is fixed. Sources: SRC-2, SRC-3. Confidence: medium.
  - Proof: SRC-2 "The 47-tab workbook is load-bearing infrastructure."
  - Proof: SRC-2 "I'm the bottleneck and I know it."
  - Proof: SRC-3 "We're winning more direct indexing mandates but our transition capacity is fixed."
- **E-11** RMs and analysts want different things from intake: RMs want speed, and analysts want complete data first. Sources: SRC-5. Confidence: medium.
  - Proof: SRC-5 "RMs want speed (48-hour turnaround) vs. Analysts want completeness (correct data before modeling)"

## Signals by source type

| Source type | What it says |
|-------------|--------------|
| Goals & initiatives | No new data this cycle. |
| Market research | No new data this cycle. One RM says that a competitor needs 48 hours (SRC-1). Nobody checked it. |
| Customers | Slow proposals and incomplete requests come first, then status, compliance rework and wash sales. |
| Development | No new data this cycle. Technology says that there is no API and no system of record (SRC-4). |
| Analytics | The request log has 54 requests from 3 months. Operations put it together from emails. |
| Product metrics | No new data this cycle. |

## Gaps and open questions

- **Riskiest:** we believe that speed wins clients, but no client or prospect was asked. In standard requests, lost ones took 11.5 days and won ones 9, but only 6 were lost. If the real reason is price or trust, a faster intake wins nobody back. Talk to 5 lost prospects first: `interview-guide.md`.
- SRC-2 is one analyst, and the workshop had the same team. So E-3 is one team's view.
- We have no cost data for a form or for file parsing. Ask the tech lead.

## Handoff

- Next agent: roadmap-agent
- Decision this pack supports: Priorities
