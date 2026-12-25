---
name: handoff-artifacts
description: Use when an Agentic-PM agent reads or writes a handoff file (Metrics baseline, Evidence Pack, Outcome Contract, Option Assessment, Product Slice, Gate A decision, Delivery evidence, Gate B decision, Engineering handoff). Gives the chain, the file locations and the rules every handoff must meet.
user-invocable: false
---

# Handoff artifacts

Agents never pass work in chat. Each agent reads one handoff file and writes the next one. The templates are in `${CLAUDE_PLUGIN_ROOT}/references/handoffs/`.

## The chain

| # | File | Written by | Lane | Read by |
|---|------|-----------|------|---------|
| 0 | `metrics-baseline.md` (optional for a first cycle) | analytics-agent | Product Lead | research-agent |
| 1 | `evidence-pack.md` | research-agent | Product Lead | roadmap-agent |
| 2 | `outcome-contract.md` | roadmap-agent | Product Lead | prototype-agent, qa-agent, analytics-agent (next cycle) |
| 3 | `option-assessment.md` | prototype-agent | Product Lead | spec-design-agent |
| 4 | `product-slice.md` | spec-design-agent | Architect | Gate A, development-agent, qa-agent |
| 5 | `gate-a-decision.md` | human (Product Lead) | Product Lead | development-agent |
| 6 | `delivery-evidence.md` | development-agent (Verdict PENDING), then qa-agent (READY or HOLD) | Engineer | Gate B |
| 7 | `gate-b-decision.md` | human (Product Lead) | Product Lead | `/agentic-pm:handoff`, or development-agent (next round), or research-agent (next cycle) |
| 8 | `engineering-handoff.md` and `handoff/` | `/agentic-pm:handoff`, then an engineer's answer | Engineer | engineers, or development-agent (next round) |

**Short path:** a slice with the section `## Short path` starts from a ready spec or a small change. Files 1 to 3 do not exist. The slice holds the KPIs, the guardrails and the proof (E-n) itself. Where a step says to read one of these files, read the slice.

## Where files go

In the user's project:

```
product/
  funnel.md                               all features and their stage
  roadmap.md                              now, next and later; made by scripts/roadmap.py
  features/<feature-slug>/<handoff files>
                          interview-guide.md   who to talk to, and what to ask
                          sources/             text copies of PDF, Office and web pages, and requests in words
                          summary.md           one page to share; made by /agentic-pm:status <feature>
                          test-set/            cases, results and rounds.md; made by scripts/test_set.py
                          production-checks.md the checks, the score and what is open; made by scripts/production_checks.py
                          prototypes/          one folder for each option, and test-plan.md
```

## Rules

1. Start from the template. Keep every `##` section, even if the content is "None".
2. Fill every `{{...}}` placeholder.
3. Be specific. The checker refuses a KPI without a number and a date, a finding without a proof, an input that nobody read, an option with nothing to try, a criterion that QA cannot test, a KPI that nothing records, a rollout that nothing stops, a cost that differs from the score, a READY below the target of the test set, and a production check that says pass without a proof.
4. Use IDs: SRC-n for sources, E-n for findings, KPI-n and G-n for metrics, O-n for options, S-n for stories.
5. Trace down the chain. Every backlog item cites E-n. The Option Assessment records `Chosen: O-n` before the spec starts. Every story cites a KPI-n and an E-n. QA reports on every S-n. The next cycle's metrics baseline reports on every KPI-n and G-n.
6. An agent only starts when its upstream files exist, or when the slice is on the short path.
7. No code before `gate-a-decision.md` says `Decision: GO`. Agents read gate files and never write them. Only a person sets the decision. Only engineers give the answer in `engineering-handoff.md`.
8. A score has a Reach with its finding, a Value with the KPI that it moves, and bands from 1 to 5: see the `prioritization-scoring` skill. A raw number may follow a band, for example `2 (€20k)`.
9. After writing a file, run the checker and fix every issue before handoff:
   `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_handoffs.py product/features/<feature-slug>`
10. Update `product/funnel.md` with the new stage.
11. A name that ends in `-<n>`, such as `delivery-evidence-1.md`, is the record of an earlier round. Never change or delete it.
