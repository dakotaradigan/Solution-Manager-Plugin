---
name: agentic-pm:roadmap
description: Product Lead lane. Run the roadmap agent to set KPIs, score the backlog on cost, time to market and value, and write the Outcome Contract.
allowed-tools: Read, Glob, Grep, Write, Bash, Agent
user-invocable: true
argument-hint: "[feature-slug]"
---

# Roadmap

Turns an Evidence Pack into a ranked, scored Outcome Contract.

## Steps

1. **Load the rules.** Load the `operating-rules` skill.

2. **Pick the feature.** Use the slug from the arguments. Else list features whose last file is `evidence-pack.md` (`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_handoffs.py --stages product/features`) and ask which one. For a feature closed at Gate A with NO-GO, offer to pick its next backlog item instead.

3. **Check the input.** `evidence-pack.md` must exist and pass the checker. If it does not, say so and suggest `/agentic-pm:research <slug>`.

4. **Run the agent.** Launch the `agentic-pm:roadmap-agent` agent with the slug. It proposes KPIs, guardrails, scores and a pick, then asks the Product Lead to confirm.

5. **Show the result.** Print the KPIs, the top 3 backlog rows with scores, the pick and the path. Show the checker result.

6. **Next step.** The prototype agent arrives in phase 3. Until then, offer to fill in the Option Assessment template with the user.
