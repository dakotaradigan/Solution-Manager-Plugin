---
name: agentic-pm:research
description: Product Lead lane. Run the research agent on your inputs to build a feature's Evidence Pack. Use to start a new feature or a new cycle.
allowed-tools: Read, Glob, Grep, Write, Edit, Bash, Agent, Skill
user-invocable: true
argument-hint: "[feature-slug] [input paths]"
---

# Research

Builds the Evidence Pack for one feature.

## Steps

1. **Load the rules.** Load the `operating-rules` skill.

2. **Set up.** If `product/` does not exist, create `product/funnel.md` from `${CLAUDE_PLUGIN_ROOT}/references/funnel-state-template.md`, `product/team-context.md` from `${CLAUDE_PLUGIN_ROOT}/references/team-context.md`, and `product/features/`. Say that the team can fill in `team-context.md` later.

3. **Pick the feature.** Use the slug from the arguments, or ask for one (lowercase, hyphens). If the folder already has `evidence-pack.md`, ask whether to revise it or start a new cycle folder (`<slug>-<n>`).

4. **Ask two things** if the arguments do not say:
   - The question this research should answer, in one sentence.
   - Where the inputs are. Default: a `research/` folder in the project. Also offer: the "Sources waiting for research" list in `product/funnel.md`, and, for a new cycle, the previous cycle's `gate-b-decision.md` and `engineering-handoff.md`.

   If the team context lists a connector for `research`, say what you will read from it for this question. Then read it and save it as `operating-rules` says, and add the file to the inputs.

   If the user has numbers, such as a CSV export, and there is no `metrics-baseline.md`, say that `/agentic-pm:analytics <slug>` can read them first. Go on without it if they say no.

5. **Run the agent.** Launch the `agentic-pm:research-agent` agent with the slug, the question and the input paths.

6. **Show the result.** Print the agent's short report and the path. Run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_handoffs.py product/features/<slug>` and show its result.

7. **Next step.** Offer `/agentic-pm:roadmap <slug>`.
