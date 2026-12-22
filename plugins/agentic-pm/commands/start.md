---
name: agentic-pm:start
description: Start here. Reads the funnel state and tells you which lane, agent or gate comes next for each feature, including after NO-GO, REWORK, HOLD and Gate B.
allowed-tools: Read, Glob, Grep, Write, Bash
user-invocable: true
---

# Start

The single entry point. It finds where each feature is in the funnel and routes to the next step.

## Steps

1. **Load the rules.** Load the `operating-rules` skill. Follow it for the whole run.

2. **Load context.** Read `product/team-context.md` if it exists, else `${CLAUDE_PLUGIN_ROOT}/references/team-context.md`. Read `product/funnel.md` if it exists.

3. **First run.** If `product/` does not exist, offer to set it up:
   - Create `product/funnel.md` from `${CLAUDE_PLUGIN_ROOT}/references/funnel-state-template.md` (remove the example row).
   - Create `product/team-context.md` from `${CLAUDE_PLUGIN_ROOT}/references/team-context.md`. Ask the user for the three lane owners, the north-star KPIs and (optional) scoring bands.
   - Create `product/features/`.

4. **Find the next step for each feature.** For each folder in `product/features/`, find the last handoff file in the chain (see the `handoff-artifacts` skill) and its decision line, then map it:

   | Last file and state | Next step | Who |
   |---------------------|-----------|-----|
   | none | research-agent: build the Evidence Pack | Product Lead lane |
   | evidence-pack.md | roadmap-agent: score and write the Outcome Contract | Product Lead lane |
   | outcome-contract.md | prototype-agent: build options, record `Chosen: O-n` in the Option Assessment | Product Lead lane |
   | option-assessment.md | spec-design-agent: write the Product Slice for the chosen option | Architect lane |
   | product-slice.md | **Gate A**: prepare `gate-a-decision.md` with `Decision: PENDING`, then ask the Product Lead | Product Lead (person) |
   | gate-a-decision.md, PENDING | Waiting on the Product Lead. Show the slice and the decision options. | Product Lead (person) |
   | gate-a-decision.md, GO | development-agent: code and tests on a branch, draft PR | Engineer lane |
   | gate-a-decision.md, REWORK | Read Conditions. Slice problem: spec-design-agent revises `product-slice.md`. Option problem: prototype-agent revises `option-assessment.md`. Then delete or archive the old gate file and return to Gate A. | Architect or Product Lead lane |
   | gate-a-decision.md, NO-GO | Close the feature in `funnel.md`. roadmap-agent picks the next backlog item from the Outcome Contract into a new feature folder. | Product Lead lane |
   | delivery-evidence.md, HOLD | development-agent fixes the failed results and known issues on the same branch, then qa-agent re-verifies. | Engineer lane |
   | delivery-evidence.md, RELEASE | A person releases. Then analytics-agent measures and prepares `gate-b-review.md` with `Decision: PENDING`. | Engineer, then Product Lead lane |
   | gate-b-review.md, PENDING | Waiting on the Product Lead. Show the KPI and guardrail results. | Product Lead (person) |
   | gate-b-review.md, CONTINUE or PIVOT | **Next cycle.** Close the row. Create `product/features/<feature-slug>-<n>/` and run research-agent with the Gate B review as a product-metrics source. | Product Lead lane |
   | gate-b-review.md, STOP | Close the feature. Add the learnings to "Sources waiting for research" in `funnel.md`. | Product Lead lane |

   Also list the items under "Sources waiting for research" in `funnel.md` as possible new features.

5. **Show the result** as a short table: feature, stage, next step, who decides. Put anything waiting on a person first. If there are no features, ask: "What goal, problem or source do you want to start with?"

6. **Run the next step** when the user picks one. If its agent is not in this version yet, say so plainly, and offer to fill in the handoff template with the user so the chain keeps moving. Never set a gate decision yourself.

## Agent availability in this version (2.0.0-alpha.1)

Handoff templates, gates, scoring and the checker are ready. The seven agents arrive in phases: research and roadmap (phase 2), prototype, spec & design and Gate A (phase 3), development and QA (phase 4), analytics and Gate B (phase 5).
