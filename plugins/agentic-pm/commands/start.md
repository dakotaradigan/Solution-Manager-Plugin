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

   Then ask these questions in one message, and say that the user can skip any of them and fill in the file later:
   - Which company and product is this for? A website is enough.
   - Who is the Product Lead, the Architect and the Engineer? One person can hold all three lanes.
   - Which one or two KPIs matter most?

   Write the answers into `product/team-context.md`. Leave scoring bands and the other sections for later. Say in one line that `/agentic-pm:setup` lets the agents use the company's own skills and data.

3. **Find the next step for each feature.** Read `product/team-context.md` and `product/funnel.md`. Then run:
   ```
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_handoffs.py --stages product/features --json
   ```
   It works out `stage`, `closed`, `who` and `next_step` from the files and today's date. Show its `next_step` as it is; never work out your own. Update `product/funnel.md` to match: the files win.

4. **Show the result** as a short table of the open features: feature, stage, next step, who. Put a gate that waits on a person first, then a live feature whose KPIs can answer now. Show a build that is with engineers, and a live feature that needs more time, as waiting. Skip closed features, except to say that a feature closed by NO-GO can still pick its next backlog item. List the items under "Sources waiting for research" in `funnel.md` as possible new features. If no feature is open, offer `/agentic-pm:roadmap` to start the next idea.

   If there are no features, ask: "What goal, problem or source do you want to start with?" Turn the answer into a short slug and a question, and offer `/agentic-pm:research <slug>`. If the answer is a spec that is ready, or a small change that they already decided, offer `/agentic-pm:spec <slug> <file or words>` instead.

5. **At stage `with-engineers`,** ask what its next step waits for: the engineers' answer, or the day when users got it. If there is news, run `/agentic-pm:handoff <slug>` to record it. Else leave it.

6. **Run the next step** when the user says yes. Never set a gate decision yourself.
