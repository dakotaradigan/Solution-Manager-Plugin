# Funnel state template

Copy to `product/funnel.md` in your project. Every agent updates its row when it writes a handoff.

Stages, in order: `sensed`, `framed`, `compared`, `defined`, `gate-a`, `building`, `verified`, `measuring`, `gate-b`, `closed`.

A second cycle after Gate B (CONTINUE or PIVOT) is a new row with its own folder, `<feature-slug>-2`. Close the old row.

| Feature | Stage | Last handoff | Gate A | Gate B | Next step | Updated |
|---------|-------|--------------|--------|--------|-----------|---------|
| example-feature | framed | outcome-contract.md | pending | pending | prototype-agent | YYYY-MM-DD |

## Sources waiting for research

New inputs that are not part of a feature yet (goals, market research, customer requests, tech debt, analytics findings, Gate B learnings).

- YYYY-MM-DD: [source], [file or link]
