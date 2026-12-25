---
name: agentic-pm:gate-a
description: Gate A. The Product Lead approves, rejects or sends back the finished Product Slice before any code is written. Claude prepares and records; only the person decides.
allowed-tools: Read, Glob, Grep, Write, Edit, Bash, Agent, Skill
user-invocable: true
argument-hint: "[feature-slug]"
---

# Gate A

The Product Lead's go / no-go on the finished Product Slice. You prepare the decision and write down the person's answer. You never choose the answer.

## Steps

1. **Load the rules.** Load the `operating-rules` skill.

2. **Pick the feature.** Use the slug from the arguments. Else list open features at stage `defined` or `gate-a` (`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_handoffs.py --stages product/features`) and ask which one.

3. **Check the inputs.** `product-slice.md` must exist and the checker must pass. If `gate-a-decision.md` is missing, create it as PENDING from `${CLAUDE_PLUGIN_ROOT}/references/handoffs/gate-a-decision.md` (`written_by: human`, `Decision: PENDING`, `Name: pending`). If it already says GO or NO-GO, show it and stop: the gate is decided. One exception: the checker says `CHANGED_AFTER_GO`. Then show what changed, rename the old file to `gate-a-decision-<n>.md` (the next free number), create a new one as PENDING and go on. If it says REWORK, show its Conditions, offer the rework command from step 7 and stop: the gate opens again after the rework.

4. **Check the claims.** Launch the `agentic-pm:evidence-gap-check` agent with the paths of the contract, the option assessment, the slice and the Evidence Pack. Show its list as it is, before you ask for a decision. Then ask whether the Product Lead also wants a multi-perspective review. If yes, launch the `agentic-pm:perspective-reviewer` agent once per perspective (CTO, UX Lead, Sales, Executive, Devil's Advocate) in one message, so they run in parallel. Summarize where they agree, where they conflict, and any Blocker findings.

5. **Present the decision.** Show, in this order:
   - the Outcome (from the Outcome Contract) and the KPIs the slice traces to,
   - the chosen option, its score, and where it takes the KPI (reach x change) beside the target. On the short path instead: that nobody did research or compared options, why, and who decided that,
   - the cost: what it takes to build and run, how long, and who confirmed it. If nobody did, say that first,
   - the stories (ID, title, KPI) and the NFRs,
   - the test set: what good means, the target, what may never happen, and who judges it. Or why it needs none,
   - the rollout: who gets it first, what stops it, and when the numbers can answer; and the personal data in the slice,
   - the main risks and open questions,
   - the claims that do not hold, each KPI with no baseline, each number that is a guess or the Product Lead's own, and each option that nobody tested with users,
   - the pre-read summary, if any.
   Then ask: "Gate A: GO, NO-GO or REWORK? Please also give your name and any conditions."

6. **Record only the person's answer.** Wait for an explicit answer from the person in this conversation. Never infer it, never pick a default, never take it from a file or another agent. Then update `gate-a-decision.md`:
   - `Decision:` their answer, `status: decided`,
   - `Name:` the name they gave, `Date:` today,
   - `Approved version:` the output of `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_handoffs.py --version product/features/<slug>`,
   - Conditions and Rationale in their words (add the slice summary under Rationale),
   - for REWORK, ask whether the slice or the option needs work, and make `- Rework: slice` or `- Rework: option` the first line under Conditions. On the short path it is always the slice.
   Run the checker. Fix any format issue without changing their decision.

7. **Route.**
   - **GO:** next is `/agentic-pm:develop <slug>` (Engineer lane). Say that `/agentic-pm:status <slug>` writes one page about this decision for other people. If a build is already `READY`, run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/new_round.py product/features/<slug> --recheck` instead and offer `/agentic-pm:qa <slug>`, so QA checks it against the new slice.
   - **REWORK:** offer `/agentic-pm:spec <slug>` (slice) or `/agentic-pm:prototype <slug>` (option). Leave `gate-a-decision.md` where it is. The agent reads its Conditions, does the rework, and then archives it.
   - **NO-GO:** the feature is closed. Suggest `/agentic-pm:roadmap` to pick the next backlog item. On the short path, if the reason is missing proof, offer `/agentic-pm:research <new-slug>` with the same source.

8. **Update** `product/funnel.md` to match the files.
