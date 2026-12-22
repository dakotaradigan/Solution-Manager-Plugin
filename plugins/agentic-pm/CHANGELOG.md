# Changelog

## 2.0.0-alpha.3 (unreleased)

Phase 3: from picked feature to an approved slice.

### Added
- `prototype-agent` (decides Option): builds a throwaway prototype per option under `prototypes/`, scores the options and records `Chosen: O-n`.
- `spec-design-agent` (decides Spec + design): writes the Product Slice and prepares Gate A as PENDING.
- `perspective-reviewer`: optional Gate A pre-read from five perspectives, run in parallel.
- Commands `/agentic-pm:prototype`, `/agentic-pm:spec` and `/agentic-pm:gate-a`. Gate A records only the person's explicit answer and archives the file on REWORK.
- Skills ported from v1 and made domain-neutral: `requirements-generator`, `nfr-definition`, `canonical-data`, `api-contracts`, `event-integration`, `migration-path`, `operating-model`. New `design-decisions` skill (tradeoffs and decision records).
- Agent checks and reference outputs for the prototype and spec agents. Live-run cases for both.


## 2.0.0-alpha.2 (unreleased)

Phase 2: the Product Lead lane's first two agents.

### Added
- `research-agent` (decides Sources, writes the Evidence Pack) with workers `theme-extractor` and `evidence-gap-check`.
- `roadmap-agent` (decides Priorities, writes the Outcome Contract) using the scoring skill.
- Commands `/agentic-pm:research` and `/agentic-pm:roadmap`.
- Skills ported from v1 and made domain-neutral: `research-synthesis`, `market-sizing`, `win-loss-analysis`, `codebase-discovery`.
- `check_handoffs.py --stages`: derives each feature's stage, closed flag and next step from the files. `start` and `status` use it and skip closed features.
- New checks: failed tests with RELEASE, acceptance criteria without results, story headings without an S-n ID, findings with unknown or no sources, confidence above 0.25 without evidence, feature slug mismatch, duplicate decision lines.
- Agent evals: `evals/agent_checks.py`, reference outputs for `sample-data/research` in `evals/expected/`, and a live runner `evals/run_agent_evals.py` (needs a signed-in `claude`, not in CI).

### Changed
- Gate signer check flags names ending in `-agent` or exactly "Claude", so a person named Claude can sign.
- Story IDs are read as `S-n` even with a colon after them.
- On Gate A REWORK, the old gate file is archived as `gate-a-decision-<n>.md`, never deleted.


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
