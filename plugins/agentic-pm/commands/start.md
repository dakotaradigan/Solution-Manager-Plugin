---
name: agentic-pm:start
description: Start here. Reads the funnel state and tells you which lane, agent and gate comes next for each feature.
allowed-tools: Read, Glob, Grep, Write, Bash
user-invocable: true
---

# Start

The single entry point. It finds where each feature is in the funnel and routes to the next step.

## Steps

1. **Load context.** Read `${CLAUDE_PLUGIN_ROOT}/references/team-context.md` (if the user filled a copy in the project, prefer `product/team-context.md`). Read `product/funnel.md` if it exists.

2. **First run.** If `product/` does not exist, offer to set it up:
   - Create `product/funnel.md` from `${CLAUDE_PLUGIN_ROOT}/references/funnel-state-template.md` (remove the example row).
   - Create `product/team-context.md` from the team context template and ask the user for the three lane owners and the north-star KPIs.
   - Create `product/features/`.

3. **Find the next step for each feature.** For each folder in `product/features/`, find the last handoff file in the chain (see the `handoff-artifacts` skill) and map it:

   | Last file | Next step | Lane |
   |-----------|-----------|------|
   | none | research-agent: build the Evidence Pack | Product Lead |
   | evidence-pack.md | roadmap-agent: score and write the Outcome Contract | Product Lead |
   | outcome-contract.md | prototype-agent: build options, write the Option Assessment | Product Lead |
   | option-assessment.md | **Gate A**: the Product Lead decides | Product Lead (human) |
   | gate-a-decision.md (GO) | spec-design-agent: write the Product Slice | Architect |
   | product-slice.md | development-agent: code and tests on a branch, draft PR | Engineer |
   | delivery-evidence.md | analytics-agent: measure, then **Gate B** | Product Lead |
   | gate-b-review.md | research-agent: next cycle with the new sources | Product Lead |

4. **Show the result** as a short table: feature, stage, next step, who decides. If there are no features, ask: "What goal, problem or source do you want to start with?"

5. **Run the next step** when the user picks one. If its agent is not in this version yet, say so plainly, and offer to fill in the handoff template by hand with the user so the chain keeps moving.

## Agent availability in this version (2.0.0-alpha.1)

Handoff templates, gates, scoring and the checker are ready. The seven agents arrive in phases: research and roadmap (phase 2), prototype, Gate A and spec & design (phase 3), development and QA (phase 4), analytics and Gate B (phase 5).
