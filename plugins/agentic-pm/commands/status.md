---
name: agentic-pm:status
description: Show every feature, its stage and its next step, and check each feature's files for gaps, broken traces and skipped gates. With a feature, writes one page about it to share.
allowed-tools: Read, Glob, Grep, Write, Edit, Bash, Skill
user-invocable: true
argument-hint: "[feature-slug]"
---

# Status

A view of the whole funnel, plus a health check on every handoff. With a feature: one page about it, to share.

## Steps

1. **Load the rules.** Load the `operating-rules` skill.

2. **Read the stages.** If `product/` does not exist, say so, offer `/agentic-pm:start` and stop. Else run:
   ```
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_handoffs.py --stages product/features --json
   ```

3. **Check each open feature.** Skip closed ones. Run:
   ```
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_handoffs.py product/features/<feature-slug>
   ```

4. **Reconcile.** If `product/funnel.md` disagrees with the files, the files win. Update it and say what changed. If a feature has an `outcome-contract.md`, also run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/roadmap.py product`, so that `product/roadmap.md` is up to date.

5. **Report.** Show this table for the open features, with `next_step` as the script gives it:

   ```
   | Feature | Stage | Next step | Who | Issues |
   ```

   Then, only if there are any:
   - **Waiting on a person:** each gate, each build that is with engineers, each live feature whose KPIs can answer now, and the feature.
   - **Issues:** the feature, the file, and the problem in plain words. Give the code in brackets. Say which command fixes it.

   End with the number of closed features.

6. **Offer one next step**, the one closest to a gate.

## One page to share

With a slug in the arguments, do this instead. The reader is a manager, a sales team or a customer team. They do not know this plugin.

1. Read the feature's files and its row in `--stages`. For a next cycle, such as `<slug>-2`, also read the files of the cycle before it.
2. Write `product/features/<slug>/summary.md` from `${CLAUDE_PLUGIN_ROOT}/references/summary.md`. Write it new each time.
3. Run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_handoffs.py --summary product/features/<slug>` and fix every issue.
4. Show the page as it is. Say that they can copy it, and that a new run makes it current.
