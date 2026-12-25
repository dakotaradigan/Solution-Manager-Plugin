---
name: agentic-pm:roadmap
description: Product Lead lane. With a feature, set KPIs, score its backlog and write the Outcome Contract. Without one, show what comes now, next and later for all features.
allowed-tools: Read, Glob, Grep, Write, Edit, Bash, Agent, Skill
user-invocable: true
argument-hint: "[feature-slug]"
---

# Roadmap

With a slug: turns that feature's Evidence Pack into a ranked, scored Outcome Contract. Without a slug: one roadmap for all features.

Load the `operating-rules` skill first.

## With a feature

1. **Check the input.** `evidence-pack.md` must exist and pass the checker. If it does not, say so and suggest `/agentic-pm:research <slug>`. For a feature closed at Gate A with NO-GO, go to "All features" and choose the next idea there.

2. **Run the agent.** Launch the `agentic-pm:roadmap-agent` agent with the slug. It writes a proposal with `status: draft`. If `outcome-contract.md` is already there as a draft, skip this step and confirm that draft.

3. **Show the proposal.** Print the KPIs with their targets, the guardrails, the top 3 backlog rows, the pick, where it takes the KPI, and the checker result. Point out each close call and each Reach that is a guess: there the score does not decide, the Product Lead does.

4. **Confirm with the Product Lead.** You ask this, because an agent cannot ask a person. Ask: "Confirm these KPIs and this pick, or tell me what to change?" Put the changes in the file, run the checker again, and set `status: handed-off` only after a yes.

5. **Next step.** Offer `/agentic-pm:prototype <slug>`.

## All features

1. **Make the roadmap.** If `product/features/` does not exist, offer `/agentic-pm:start` and stop. Else run:
   ```
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/roadmap.py product
   ```
   It writes `product/roadmap.md` from the scores in the features' own files. If it says that the room for features is not set, ask: "How many features can your team build at the same time?" Save the answer in `product/team-context.md` as `- Features at the same time: <number>` under "People in each lane", and run it again.

2. **Show it as it is.** Say in one or two lines what stands out: a close call, too many features in Now, or an idea that scores low because it serves another goal.

3. **Ask one question:** "Is this the right order? Tell me what to move and why, or what we will not do." For each change, add a line under "Changes by the Product Lead": `- <what>: now, next, later or no. <why> (<name>, <date>)`. Use their reason. Run the script again. Never change the table by hand, and never add a change that nobody asked for.

4. **Next step.** For an open feature, offer its next step. For an idea in Now or Next, offer to start it: ask for a short slug, launch the `agentic-pm:roadmap-agent` agent with the idea, the feature it comes from and the slug, and go on with step 3 of "With a feature".
