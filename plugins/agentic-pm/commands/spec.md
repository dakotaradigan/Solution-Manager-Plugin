---
name: agentic-pm:spec
description: Architect lane. Run the spec & design agent to turn the chosen option into the Product Slice, ready for Gate A.
allowed-tools: Read, Glob, Grep, Write, Edit, Bash, Agent, Skill
user-invocable: true
argument-hint: "[feature-slug]"
---

# Spec

Writes the Product Slice: Epic, stories traced to KPIs and evidence, acceptance criteria, design, NFRs.

## Steps

1. **Load the rules.** Load the `operating-rules` skill.

2. **Pick the feature.** Use the slug from the arguments. Else list open features at stage `compared` (`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_handoffs.py --stages product/features`) and ask which one. A Gate A REWORK on the slice is at this stage too.

3. **Check the input.** `option-assessment.md` must exist, record `Chosen: O-n`, pass the checker, and not be a draft. If not, suggest `/agentic-pm:prototype <slug>`.

4. **Run the agent.** Launch the `agentic-pm:spec-design-agent` agent with the slug.

5. **Show the result.** Print the Epic, the story list (ID, title, KPI), the design decisions, the rollout (who first, what stops it, when to judge), and the checker result.

6. **Confirm the cost.** You ask this, because an agent cannot ask a person. Show the estimate, and say if it differs from the one that the option was scored with. Ask: "Does someone who knows the code agree with this? Give the name, or the number that you would use." Write the name and the date behind `Confirmed by:`. If nobody can say it now, leave "nobody yet": Gate A shows that. If a band changes, change the row and the score of the chosen option in `option-assessment.md` too. Run the checker again. A `CLOSE_CALL` now means that the cost opened the choice again. Then ask the Product Lead: keep the option (add `Product Lead's call: <why> (<name>, <date>)`), or go back to `/agentic-pm:prototype <slug>`?

7. **Next step.** Offer `/agentic-pm:gate-a <slug>` for the Product Lead.
