---
name: agentic-pm:research
description: Product Lead lane. Run the research agent on your inputs to build a feature's Evidence Pack. Use to start a new feature or a new cycle.
allowed-tools: Read, Glob, Grep, Write, Edit, Bash, Agent, Skill, WebSearch
user-invocable: true
argument-hint: "[feature-slug] [files, folders, links, the web]"
---

# Research

Builds the Evidence Pack for one feature.

## Steps

1. **Load the rules.** Load the `operating-rules` skill.

2. **Set up.** If `product/` does not exist, create `product/funnel.md` from `${CLAUDE_PLUGIN_ROOT}/references/funnel-state-template.md`, `product/team-context.md` from `${CLAUDE_PLUGIN_ROOT}/references/team-context.md`, and `product/features/`. Say that the team can fill in `team-context.md` later.

3. **Pick the feature.** Use the slug from the arguments, or ask for one (lowercase, hyphens). If the folder already has `evidence-pack.md`, ask whether to revise it or start a new cycle folder (`<slug>-<n>`).

4. **Ask two things** if the arguments do not say:
   - The question this research should answer, in one sentence.
   - Which inputs to use. They can pick more than one. Default: a `research/` folder in the project. Text, CSV, Word, PowerPoint, Excel and PDF files all work. Also offer: the web, for competitors and market facts (the search words leave the company, so they hold public names only), the "Sources waiting for research" list in `product/funnel.md`, and, for a new cycle, the previous cycle's `gate-b-decision.md` and `engineering-handoff.md`.

   For the web, the agent must know the company. If "Company and market" in `product/team-context.md` has no company, also ask for the website, and who they lose deals to. Save the answer there.

   If the team context names a connector that can help, read it as `operating-rules` says and add the file to the inputs.

   If the user has numbers, such as a CSV export, and there is no `metrics-baseline.md`, say that `/agentic-pm:analytics <slug>` can read them first. Go on without it if they say no.

5. **Run the agent.** Launch the `agentic-pm:research-agent` agent with the slug, the question and the inputs. Say "the web" only if the user picked it.

6. **Show the result.** Print the agent's short report and the path. Always name the inputs that nobody could read. If the agent proposes lines for "Company and market", ask "Is this right?" and save the answer in `product/team-context.md`, so that nobody has to ask again. Run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_handoffs.py product/features/<slug>` and show its result.

7. **Next step.** Offer `/agentic-pm:roadmap <slug>`. If there is an `interview-guide.md`, say who to talk to and what it can change, and let the user do that first. When their notes are in `research/`, this command adds them to the pack.
