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

| ID | Type | Location | Date |
|----|------|----------|------|
| SRC-1 | {{goals \| market \| customers \| development \| analytics \| product-metrics}} | {{file path or link}} | {{YYYY-MM-DD}} |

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

## Gaps and open questions

- {{What we do not know yet, and how to find out}}

## Handoff

- Next agent: roadmap-agent
- Decision this pack supports: Priorities
