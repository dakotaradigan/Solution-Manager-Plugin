# Changelog

## 2.0.0-alpha.1 (unreleased)

First preview of Agentic-PM, the successor to `solution-work` v1.

### Added
- Plugin `agentic-pm` with commands `start`, `status`, `help`.
- `operating-rules` skill: lanes, chain, gate order and the hard rules (never sign a gate, never merge, never deploy). Every command loads it first.
- 7 handoff templates, in chain order: Evidence Pack, Outcome Contract, Option Assessment, Product Slice, Gate A decision, Delivery evidence, Gate B review.
- Gate A approves the finished Product Slice before any code. Gate B reviews the outcome after a RELEASE. Agents may leave gates `PENDING`. Only a person decides.
- `start` routes for every state, including NO-GO, REWORK, HOLD, STOP and a next cycle after Gate B.
- Skills: `handoff-artifacts`, `prioritization-scoring` (cost / time to market / value; team bands read from `product/team-context.md` first).
- Domain-neutral team context template and generic checklists.
- `scripts/check_handoffs.py`: checks structure, traceability, bands and score math, option choice, gate order and signatures, and QA verdicts.
- Eval harness (`evals/`): golden fixture, sample metrics check, 5 valid-state cases and 35 break cases, run in CI.
- Sample metrics data (`sample-data/metrics/`).
- Mermaid diagrams in `diagrams/`.

### Not yet included
- The 7 agents. They arrive in phases 2 to 5.
