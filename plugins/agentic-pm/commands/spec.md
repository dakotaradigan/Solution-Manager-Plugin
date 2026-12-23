---
name: agentic-pm:spec
description: Architect lane. Run the spec & design agent to turn the chosen option into the Product Slice, then prepare Gate A for the Product Lead.
allowed-tools: Read, Glob, Grep, Write, Edit, Bash, Agent, Skill
user-invocable: true
argument-hint: "[feature-slug]"
---

# Spec

Writes the Product Slice: Epic, stories traced to KPIs and evidence, acceptance criteria, design, NFRs. Then prepares Gate A as PENDING.

## Steps

1. **Load the rules.** Load the `operating-rules` skill.

2. **Pick the feature.** Use the slug from the arguments. Else list open features at stage `compared` (`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_handoffs.py --stages product/features`) and ask which one. A Gate A REWORK on the slice is at this stage too.

3. **Check the input.** `option-assessment.md` must exist, record `Chosen: O-n`, pass the checker, and not be a draft. If not, suggest `/agentic-pm:prototype <slug>`.

4. **Run the agent.** Launch the `agentic-pm:spec-design-agent` agent with the slug.

5. **Show the result.** Print the Epic, the story list (ID, title, KPI), the design decisions, and the checker result.

6. **Next step.** Gate A is now PENDING. Offer `/agentic-pm:gate-a <slug>` for the Product Lead.
