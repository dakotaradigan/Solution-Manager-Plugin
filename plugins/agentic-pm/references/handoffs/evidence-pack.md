---
artifact: evidence-pack
feature: {{feature-slug}}
written_by: research-agent
lane: product-lead
upstream: []
company_skills: []
status: {{draft | handed-off}}
---

# Evidence Pack: {{feature or problem name}}

## Question

{{The one question this pack answers. Example: "Why do trial users drop off before day 7?"}}

## Sources

Inputs: {{`research/`, the web}}

| ID | Type | Location | Date |
|----|------|----------|------|
| SRC-1 | {{goals \| market \| customers \| development \| analytics \| product-metrics}} | {{research/notes.md, or sources/report.pdf.txt (from research/report.pdf)}} | {{YYYY-MM-DD}} |

## Findings

Each finding has an ID, its sources, a confidence level, and a proof from each source. Every number in a finding is in a proof.

- **E-1** {{finding}}. Sources: {{SRC-1, SRC-2}}. Confidence: {{high \| medium \| low}}.
  - Proof: {{SRC-1}} "{{exact words from the source}}"
  - Proof: {{SRC-2}} {{share(status = open)}} = {{41%}}

## Signals by source type

| Source type | What it says |
|-------------|--------------|
| Goals & initiatives | {{...}} |
| Market research | {{...}} |
| Customers | {{...}} |
| Development | {{...}} |
| Analytics | {{...}} |
| Product metrics | {{...}} |

### Competitors

{{Only if the web is an input. Else delete this part.}}

| Competitor | How it solves this problem | Price | Weak spot | Evidence |
|------------|----------------------------|-------|-----------|----------|
| {{name}} | {{what it does today}} | {{price, or "not found"}} | {{what its users complain about, or "not found"}} | {{E-3, E-4}} |

{{What this means for us: match it, beat it or leave it, and why.}}

## Gaps and open questions

- {{Riskiest first: what we believe but do not know, what goes wrong if it is not true, and how to find out}}
- {{Not read: a file that nobody could read, and why}}

## Handoff

- Next agent: roadmap-agent
- Decision this pack supports: Priorities
