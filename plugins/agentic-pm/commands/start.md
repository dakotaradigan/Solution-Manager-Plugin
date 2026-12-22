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

4. **Find the next step for each feature.** Run:
   ```
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_handoffs.py --stages product/features --json
   ```
   It derives each feature's stage, whether it is closed, and the next step from the files alone. A feature is closed after a Gate A NO-GO, a Gate B STOP, or a Gate B CONTINUE or PIVOT whose next cycle folder (`<slug>-<n>`) exists. **Skip closed features.** Update `product/funnel.md` to match: the files win.

   What each open state means:

   | Last file and state | Next step | Who |
   |---------------------|-----------|-----|
   | none | `/agentic-pm:research`: build the Evidence Pack | Product Lead lane |
   | evidence-pack.md | `/agentic-pm:roadmap`: score and write the Outcome Contract | Product Lead lane |
   | outcome-contract.md | `/agentic-pm:prototype`: build options, record `Chosen: O-n` | Product Lead lane |
   | option-assessment.md | `/agentic-pm:spec`: write the Product Slice for the chosen option | Architect lane |
   | product-slice.md | **Gate A**: `/agentic-pm:gate-a` prepares the decision as PENDING and asks the Product Lead | Product Lead (person) |
   | gate-a-decision.md, PENDING | Waiting on the Product Lead: `/agentic-pm:gate-a` | Product Lead (person) |
   | gate-a-decision.md, GO | `/agentic-pm:develop`: code and tests on a branch, draft PR, delivery evidence PENDING | Engineer lane |
   | delivery-evidence.md, PENDING | `/agentic-pm:qa`: verify every acceptance criterion, give RELEASE or HOLD | Engineer lane |
   | gate-a-decision.md, REWORK | Rename the gate file to `gate-a-decision-<n>.md` (keep it as the record, never delete it). Read its Conditions. Slice problem: `/agentic-pm:spec`. Option problem: `/agentic-pm:prototype`. Then back to Gate A. | Architect or Product Lead lane |
   | delivery-evidence.md, HOLD | `/agentic-pm:develop`: archive the file as `delivery-evidence-<n>.md`, fix the failed results on the same branch, then `/agentic-pm:qa` again. | Engineer lane |
   | delivery-evidence.md, RELEASE, `Merged by: not merged` (stage `verified`) | A person merges the PR and releases, and records their name under `Merged by`. | Engineer (person) |
   | delivery-evidence.md, RELEASE, merged (stage `measuring`) | `/agentic-pm:analytics`: measure every KPI and guardrail once there is data, prepare `gate-b-review.md` as PENDING | Product Lead lane |
   | gate-b-review.md, PENDING | Waiting on the Product Lead: `/agentic-pm:gate-b` | Product Lead (person) |
   | gate-b-review.md, CONTINUE or PIVOT (no next folder yet) | **Next cycle.** Create `product/features/<slug>-<n>/` and run `/agentic-pm:research` with the Gate B review as a product-metrics source. | Product Lead lane |

   For closed features, offer only: after NO-GO, `/agentic-pm:roadmap` to pick the next backlog item; after STOP, nothing. Also list the items under "Sources waiting for research" in `funnel.md` as possible new features.

5. **Show the result** as a short table: feature, stage, next step, who decides. Put anything waiting on a person first. If there are no features, ask: "What goal, problem or source do you want to start with?"

6. **Run the next step** when the user picks one. If its agent is not in this version yet, say so plainly, and offer to fill in the handoff template with the user so the chain keeps moving. Never set a gate decision yourself.

## Agent availability in this version (2.0.0-alpha.5)

Ready: research-agent (`/agentic-pm:research`), roadmap-agent (`/agentic-pm:roadmap`), prototype-agent (`/agentic-pm:prototype`), spec-design-agent (`/agentic-pm:spec`), Gate A (`/agentic-pm:gate-a`), development-agent (`/agentic-pm:develop`), qa-agent (`/agentic-pm:qa`), analytics-agent (`/agentic-pm:analytics`) and Gate B (`/agentic-pm:gate-b`), plus the handoff templates, scoring and checker. All seven agents are in this version.
