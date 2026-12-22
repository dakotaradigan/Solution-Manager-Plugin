---
name: agentic-pm:analytics
description: Product Lead lane. Run the analytics agent after release to measure every KPI and guardrail and prepare Gate B as PENDING.
allowed-tools: Read, Glob, Grep, Write, Edit, Bash, Agent
user-invocable: true
argument-hint: "[feature-slug] [metrics file or folder]"
---

# Analytics

Measures a released feature and prepares the Gate B review for the Product Lead.

## Steps

1. **Load the rules.** Load the `operating-rules` skill.

2. **Pick the feature.** Use the slug from the arguments. Else list open features at stage `measuring` (`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_handoffs.py --stages product/features`) and ask which one.

3. **Check the input.** `delivery-evidence.md` must say `Verdict: RELEASE` and name the person who merged it. If it says RELEASE but `Merged by: not merged`, ask whether it is released, and who merged it; record their answer under `Merged by`. Never fill it in yourself.

4. **Find the data.** Use the metrics path from the arguments. Else ask where each KPI's data is (a CSV export, a query result, a folder), and on what date the change went live.

5. **Run the agent.** Launch the `agentic-pm:analytics-agent` agent with the slug, the data paths and the release date.

6. **Show the result.** Print the KPI and guardrail tables, the learnings, the new sources, and the checker result.

7. **Next step.** Gate B is now PENDING. Suggest `/agentic-pm:gate-b <slug>` for the Product Lead.
