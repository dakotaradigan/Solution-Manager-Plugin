# Changelog

## 2.0.0-alpha.1 (2026-12-21)

First preview of Agentic-PM, the successor to `solution-work` v1.

### Added
- Plugin `agentic-pm` with commands `start`, `status`, `help`.
- 7 handoff templates: Evidence Pack, Outcome Contract, Option Assessment, Gate A decision, Product Slice, Delivery evidence, Gate B review.
- Gate rules (`references/gates.md`) and funnel state template.
- Skills: `handoff-artifacts`, `prioritization-scoring` (cost / time to market / value).
- Domain-neutral team context template and generic checklists.
- `scripts/check_handoffs.py`: checks structure, traceability, score math and gates.
- Eval harness (`evals/`) with a golden fixture and 16 break cases, run in CI.
- Mermaid diagrams in `diagrams/`.

### Not yet included
- The 7 agents. They arrive in phases 2 to 5.
