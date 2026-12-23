---
name: agentic-pm:start
description: Start here. Shows where each feature is, what comes next and who decides, then offers to run that step. Sets up the project on the first run.
allowed-tools: Read, Glob, Grep, Write, Edit, Bash, Skill
user-invocable: true
---

# Start

The single entry point. It finds where each feature is in the funnel and runs the next step with the user.

## Steps

1. **Load the rules.** Load the `operating-rules` skill. Follow it for the whole run.

2. **First run.** If `product/` does not exist, say in one line what you will create, then create it:
   - `product/funnel.md` from `${CLAUDE_PLUGIN_ROOT}/references/funnel-state-template.md`,
   - `product/team-context.md` from `${CLAUDE_PLUGIN_ROOT}/references/team-context.md`,
   - `product/features/`.

   Then ask two questions, and say that the user can skip both and fill in the file later:
   - Who is the Product Lead, the Architect and the Engineer? One person can hold all three lanes.
   - Which one or two KPIs matter most?

   Write the answers into `product/team-context.md`. Leave scoring bands and the other sections for later.

3. **Find the next step for each feature.** Read `product/team-context.md` and `product/funnel.md`. Then run:
   ```
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_handoffs.py --stages product/features --json
   ```
   It works out `stage`, `closed`, `who` and `next_step` from the files alone. Show its `next_step` as it is; never work out your own. Update `product/funnel.md` to match: the files win.

4. **Show the result** as a short table of the open features: feature, stage, next step, who. Put a gate or a merge that waits on a person first. Skip closed features, except to say that a feature closed by NO-GO can still pick its next backlog item. List the items under "Sources waiting for research" in `funnel.md` as possible new features.

   If there are no features, ask: "What goal, problem or source do you want to start with?" Turn the answer into a short slug and a question, and offer `/agentic-pm:research <slug>`.

5. **At stage `verified`,** ask if the build is merged and released, and by whom. Record only the name the user gives, under `Merged by` in `delivery-evidence.md`. Leave it if it is not merged yet.

6. **Run the next step** when the user says yes. Never set a gate decision yourself.
