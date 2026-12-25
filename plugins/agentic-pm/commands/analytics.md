---
name: agentic-pm:analytics
description: Product Lead lane. Run the analytics agent to see where your numbers stand before research starts, or how they moved after engineers took the last feature live. Optional.
allowed-tools: Read, Glob, Grep, Write, Edit, Bash, Agent, Skill
user-invocable: true
argument-hint: "[feature-slug] [metrics file or folder]"
---

# Analytics

Writes the metrics baseline that a feature or a new cycle starts from.

## Steps

1. **Load the rules.** Load the `operating-rules` skill.

2. **Pick the feature.** Use the slug from the arguments. Else run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_handoffs.py --stages product/features` and offer:
   - a new cycle for a feature that engineers merged (`next_step` gives its name, `<slug>-<n>`),
   - an open feature at stage `new`,
   - a new feature.

   If the folder has an `evidence-pack.md` already, research is done: offer the next cycle folder instead. Create the folder if it does not exist.

3. **Find the data.** Use the metrics path from the arguments. Else, if the team context names a connector for metrics (for example Datadog), read the KPIs from it as `operating-rules` says. Else ask where the numbers are (a CSV export, a query result, a folder). For a feature that went live, also ask on what date.

4. **Run the agent.** Launch the `agentic-pm:analytics-agent` agent with the slug, the data paths and the go-live date if there is one.

5. **Show the result.** Print the metrics table, last cycle's targets with their ranges and met, not met or too early, what the numbers say, and the checker result. For `too early`, say when to run this again. Do not call it a success or a failure.

6. **Next step.** Offer `/agentic-pm:research <slug>`.
