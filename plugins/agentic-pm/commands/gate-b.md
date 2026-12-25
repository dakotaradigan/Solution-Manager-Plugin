---
name: agentic-pm:gate-b
description: Gate B. The Product Lead decides what happens with the finished build - HAND-OFF to engineers, ANOTHER-ROUND, PIVOT or STOP. Claude prepares and records; only the person decides.
allowed-tools: Read, Glob, Grep, Write, Edit, Bash, Skill
user-invocable: true
argument-hint: "[feature-slug]"
---

# Gate B

The Product Lead decides if engineers get the build. You present it and write down the person's answer. You never choose the answer.

## Steps

1. **Load the rules.** Load the `operating-rules` skill.

2. **Pick the feature.** Use the slug from the arguments. Else list open features at stage `verified` or `gate-b` (`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_handoffs.py --stages product/features`) and ask which one.

3. **Check the inputs.** `delivery-evidence.md` must say `Verdict: READY` and the checker must pass. If not, show the next step from the checker and stop. If `gate-b-decision.md` already has a decision, show it and stop: the gate is decided.

4. **Prepare the file.** If `gate-b-decision.md` does not exist, write it from `${CLAUDE_PLUGIN_ROOT}/references/handoffs/gate-b-decision.md` with `Decision: PENDING`, `status: pending`, `Name: pending`, `Date: pending`. Fill in "What engineers would get" from the delivery evidence.

5. **Present the build.** Show, in this order:
   - what users can do now, one line per story,
   - the results: acceptance criteria, test counts, and how to try it (the switch and the command),
   - the test set: the score of the first and the last round beside the target, which cases still fail, what we tried and undid, and how many outputs a person read,
   - the production checks: the score, and each open one with its reason and owner,
   - the open items: known issues, and anything that nobody could check,
   - the KPIs it should move. They are not measured yet, because nothing is live.

   Then ask: "Gate B: HAND-OFF, ANOTHER-ROUND, PIVOT or STOP? Please also give your name."
   - HAND-OFF: engineers get the branch.
   - ANOTHER-ROUND: improve this build first. Ask what must change. With a test set, each point becomes a case.
   - PIVOT: keep the outcome, change the approach. Ask what to try next.
   - STOP: close the feature.

6. **Record only the person's answer.** Wait for an explicit answer from the person in this conversation. Never infer it, and never pick a default. Then update `gate-b-decision.md`: `Decision:` their answer, `status: decided`, `Name:` the name they gave, `Date:` today, their reason, and their points under "What to change". Run the checker. Fix any format issue without changing their decision.

7. **Next step.** The files stay where they are: the agent that does the rework archives them.
   - **HAND-OFF:** offer `/agentic-pm:handoff <slug>`.
   - **ANOTHER-ROUND:** offer `/agentic-pm:develop <slug>`.
   - **PIVOT:** create the next cycle folder `product/features/<slug>-<n>/` (`<slug>-2` after `<slug>`). Offer `/agentic-pm:research <slug>-<n>`, with this file as a source and the person's new approach as the question.
   - **STOP:** copy the learnings to "Sources waiting for research" in `product/funnel.md`.

8. **Update** `product/funnel.md` to match the files.
