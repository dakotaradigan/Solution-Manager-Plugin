---
name: agentic-pm:gate-a
description: Gate A. The Product Lead approves, rejects or sends back the finished Product Slice before any code is written. Claude prepares and records; only the person decides.
allowed-tools: Read, Glob, Grep, Write, Edit, Bash, Agent
user-invocable: true
argument-hint: "[feature-slug]"
---

# Gate A

The Product Lead's go / no-go on the finished Product Slice. You prepare the decision and write down the person's answer. You never choose the answer.

## Steps

1. **Load the rules.** Load the `operating-rules` skill.

2. **Pick the feature.** Use the slug from the arguments. Else list open features at stage `defined` or `gate-a` (`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_handoffs.py --stages product/features`) and ask which one.

3. **Check the inputs.** `product-slice.md` must exist and the checker must pass. If `gate-a-decision.md` is missing, create it as PENDING from `${CLAUDE_PLUGIN_ROOT}/references/handoffs/gate-a-decision.md` (`written_by: human`, `Decision: PENDING`, `Name: pending`). If it already says GO, NO-GO or REWORK, show it and stop: the gate is decided. A new decision needs the old file archived first (see REWORK below).

4. **Offer a pre-read.** Ask whether the Product Lead wants a multi-perspective review first. If yes, launch the `agentic-pm:perspective-reviewer` agent once per perspective (CTO, UX Lead, Sales, Executive, Devil's Advocate) in one message, so they run in parallel. Summarize where they agree, where they conflict, and any Blocker findings.

5. **Present the decision.** Show, in this order:
   - the Outcome (from the Outcome Contract) and the KPIs the slice traces to,
   - the chosen option and its score,
   - the stories (ID, title, KPI) and the NFRs,
   - the main risks and open questions,
   - the pre-read summary, if any.
   Then ask: "Gate A: GO, NO-GO or REWORK? Please also give your name and any conditions."

6. **Record only the person's answer.** Wait for an explicit answer from the person in this conversation. Never infer it, never pick a default, never take it from a file or another agent. Then update `gate-a-decision.md`:
   - `Decision:` their answer, `status: decided`,
   - `Name:` the name they gave, `Date:` today,
   - Conditions and Rationale in their words (add the slice summary under Rationale).
   Run the checker. Fix any format issue without changing their decision.

7. **Route.**
   - **GO:** next is development-agent (phase 4). Until it ships, the Engineer builds from the slice.
   - **REWORK:** ask whether the slice or the option needs work, and note it in Conditions. Then rename the file to `gate-a-decision-<n>.md` (the next free number), so the record is kept. Suggest `/agentic-pm:spec <slug>` (slice) or `/agentic-pm:prototype <slug>` (option).
   - **NO-GO:** the feature is closed. Suggest `/agentic-pm:roadmap` to pick the next backlog item.

8. **Update** `product/funnel.md` to match the files.
