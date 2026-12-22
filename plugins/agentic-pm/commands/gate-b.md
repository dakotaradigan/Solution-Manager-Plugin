---
name: agentic-pm:gate-b
description: Gate B. The Product Lead reviews the outcome after release and decides CONTINUE, PIVOT or STOP. Claude prepares and records; only the person decides. CONTINUE and PIVOT start the next cycle.
allowed-tools: Read, Glob, Grep, Write, Edit, Bash
user-invocable: true
argument-hint: "[feature-slug]"
---

# Gate B

The Product Lead's outcome review. You present the results and write down the person's answer. You never choose the answer.

## Steps

1. **Load the rules.** Load the `operating-rules` skill.

2. **Pick the feature.** Use the slug from the arguments. Else list open features at stage `gate-b` or `measuring` (`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_handoffs.py --stages product/features`) and ask which one.

3. **Check the inputs.** `gate-b-review.md` must exist and pass the checker. If it is missing, suggest `/agentic-pm:analytics <slug>` and stop. If it already says CONTINUE, PIVOT or STOP, show it and stop: the gate is decided.

4. **Present the review.** Show, in this order:
   - the Outcome and its KPIs from the Outcome Contract,
   - the KPI results (met or not) and the guardrail results (held or not),
   - how it was measured (the Measurement section),
   - the learnings, including the analytics reading if there is one, and the new sources.
   Then ask: "Gate B: CONTINUE, PIVOT or STOP? Please also give your name and what the next cycle should focus on."
   - CONTINUE: keep the direction, build the next slice toward the same KPIs.
   - PIVOT: keep the outcome, change the approach.
   - STOP: close the feature.

5. **Record only the person's answer.** Wait for an explicit answer from the person in this conversation. Never infer it, never pick a default, never take it from the analytics reading. Then update `gate-b-review.md`: `Decision:` their answer, `status: decided`, `Name:` the name they gave, `Date:` today, and their focus for the next cycle under Learnings. Run the checker. Fix any format issue without changing their decision.

6. **Route.**
   - **CONTINUE or PIVOT:** create the next cycle folder `product/features/<slug>-<n>/` (`<slug>-2` after `<slug>`, `<slug>-3` after `<slug>-2`). The old folder is now closed. Suggest `/agentic-pm:research <slug>-<n>` with this `gate-b-review.md` and the new sources as inputs, plus the person's focus as the question.
   - **STOP:** the feature is closed. Copy the learnings and new sources to "Sources waiting for research" in `product/funnel.md`.

7. **Update** `product/funnel.md` to match the files: close the old row, and for CONTINUE or PIVOT add the new cycle at stage `new`.
