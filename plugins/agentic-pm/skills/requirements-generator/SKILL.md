---
name: requirements-generator
description: Use when writing the stories, acceptance criteria and NFRs of a Product Slice from the chosen option, the Outcome Contract KPIs and the Evidence Pack findings.
user-invocable: false
---

# Requirements Generator

How spec-design-agent turns a chosen option into stories a developer and QA can work from.

## When to Use

- Synthesized problem statements exist and need to become actionable requirements
- User asks to "generate requirements", "write user stories", "define acceptance criteria"
- Moving from discovery/research phase to execution/build phase

## Output Artifacts

1. **User Stories** — As a [persona], I want [action], so that [outcome]. MoSCoW prioritized.
2. **Acceptance Criteria** — Given/When/Then format, happy path + edge cases.
3. **Non-Functional Requirements** — Performance, data quality, security, scalability. Only what's evidenced.
4. **Dependency Map** — Implementation ordering based on story dependencies.

## Key Principles

- Requirements trace to problem statements which trace to research. Full chain.
- Do not generate requirements for problems not surfaced in research.
- Flag assumptions explicitly.
- NFRs must be measurable (not "fast" but "< 200ms p95 latency").
- MoSCoW prioritization based on frequency and severity from research, not gut feel.

## In a Product Slice

- Each story is `### S-n Title`, written "As a ..., I want ..., so that ...".
- Each story has `- Traces to: KPI-n` and `- Evidence: E-n`, taken from the Outcome Contract and the Evidence Pack.
- Each story has 2 to 5 acceptance criteria as `- [ ] Given ..., when ..., then ...`. Include at least one edge case.
- Keep the slice small: the fewest stories that move the KPI. Put the rest under "Out of scope".
