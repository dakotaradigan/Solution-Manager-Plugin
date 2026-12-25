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

3. **Show the proposal.** Print the KPIs with their targets, the guardrails, the top 3 backlog rows, the pick, and the checker result. Then say in plain words what the pick stands on: who it reaches, what changes for each of them, where that takes the KPI, and if each number comes from a finding or is a guess. Point out each close call: there the score does not decide, the Product Lead does.

4. **Confirm with the Product Lead.** You ask this, because an agent cannot ask a person. Ask: "Do the KPIs, the pick and its two estimates (reach and change) fit what you know? Tell me what to change." Then put their answer in the file:
   - **Another number.** Write "Product Lead" behind it: `60% (Product Lead)`, `4 (KPI-1 -2 days, Product Lead)`, or `0.5 (Product Lead)` for Confidence. It needs no finding, and allows a Confidence of 0.5 at most. Compute the bands and scores again, and sort.
   - **Another pick, for a reason that no score has,** such as compliance or strategy. Change "Picked feature" and add `Product Lead's call: <their reason> (<name>, <date>)`.

   Run the checker again, and set `status: handed-off` only after a yes.

5. **Next step.** Offer `/agentic-pm:prototype <slug>`.

## All features

1. **Make the roadmap.** If `product/features/` does not exist, offer `/agentic-pm:start` and stop. Else run:
   ```
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/roadmap.py product
   ```
   It writes `product/roadmap.md` from the scores in the features' own files. If it says that the room for features is not set, ask: "How many features can your team build at the same time?" Save the answer in `product/team-context.md` as `- Features at the same time: <number>` under "People in each lane", and run it again.

2. **Show it as it is.** Say in one or two lines what stands out: a shipped feature whose KPIs nobody checked, a close call, too many features in Now, or an idea that scores low because it serves another goal.

3. **Ask one question:** "Is this the right order? Tell me what to move and why, or what we will not do." For each change, add a line under "Changes by the Product Lead": `- <what>: now, next, later or no. <why> (<name>, <date>)`. Use their reason. Run the script again. Never change the table by hand, and never add a change that nobody asked for.

4. **Next step.** For an open feature, offer its next step. For an idea in Now or Next, offer to start it: ask for a short slug, launch the `agentic-pm:roadmap-agent` agent with the idea, the feature it comes from and the slug, and go on with step 3 of "With a feature".
