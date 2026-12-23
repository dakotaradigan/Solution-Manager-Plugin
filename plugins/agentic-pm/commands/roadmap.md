---
name: agentic-pm:roadmap
description: Product Lead lane. Run the roadmap agent to set KPIs, score the backlog on cost, time to market and value, and write the Outcome Contract.
allowed-tools: Read, Glob, Grep, Write, Edit, Bash, Agent, Skill
user-invocable: true
argument-hint: "[feature-slug]"
---

# Roadmap

Turns an Evidence Pack into a ranked, scored Outcome Contract.

## Steps

1. **Load the rules.** Load the `operating-rules` skill.

2. **Pick the feature.** Use the slug from the arguments. Else list features whose last file is `evidence-pack.md` (`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_handoffs.py --stages product/features`) and ask which one. For a feature closed at Gate A with NO-GO, offer to pick its next backlog item instead.

3. **Check the input.** `evidence-pack.md` must exist and pass the checker. If it does not, say so and suggest `/agentic-pm:research <slug>`.

4. **Run the agent.** Launch the `agentic-pm:roadmap-agent` agent with the slug. It writes a proposal with `status: draft`. If `outcome-contract.md` is already there as a draft, skip this step and confirm that draft.

5. **Show the proposal.** Print the KPIs with their targets, the guardrails, the top 3 backlog rows with scores, the pick and the checker result.

6. **Confirm with the Product Lead.** You ask this, because an agent cannot ask a person. Ask: "Confirm these KPIs and this pick, or tell me what to change?" Put the changes in the file, run the checker again, and set `status: handed-off` only after a yes.

7. **Next step.** Offer `/agentic-pm:prototype <slug>`.
