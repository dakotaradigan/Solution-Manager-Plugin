---
name: agentic-pm:handoff
description: Give the finished branch to engineers after Gate B says HAND-OFF. Packs the branch, writes the PR text and the commands, and later records the engineers' answer and the day when users got it. Never pushes.
allowed-tools: Read, Glob, Grep, Write, Edit, Bash, Skill
user-invocable: true
argument-hint: "[feature-slug]"
---

# Handoff

Gives engineers all they need to review, push and go live. Agentic-PM stops here: it does not push, open the PR, merge or deploy.

## Steps

1. **Load the rules.** Load the `operating-rules` and `handoff-artifacts` skills.

2. **Pick the feature.** Use the slug from the arguments. Else list open features at stage `handoff`, `with-engineers` or `live` (`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_handoffs.py --stages product/features`) and ask which one. At stage `with-engineers`, or at `live` when the go-live date changed or the switch is off again, go to step 6. At any other stage, show its next step and stop.

3. **Pack the branch.** Find the repository in `product/team-context.md`, then run:
   ```
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/pack_handoff.py product/features/<slug> <repository>
   ```
   If it says "Not ready", explain why in plain words, give the command that fixes it, and stop. Tell the user about each warning.

4. **Write two files** from the templates in `${CLAUDE_PLUGIN_ROOT}/references/handoffs/`:
   - `handoff/pr-description.md`: from the Product Slice, the delivery evidence, the commits and the diff. Name each skill that the script lists. If the repository has its own PR template, use its headings and keep this content. Take the go-live guide from the slice's Rollout and from `production-checks.md`. Give its score, and each open check with its ID. Say plainly that agents wrote the code, and who approved the handoff.
   - `engineering-handoff.md`: the values and commands from the script, `status: waiting`, `Answer: PENDING`, `Name: pending`, `Date: pending`. Under Open items, list each open production check with its owner.

   Run the checker and fix every issue.

5. **Show the result.** Give the branch, the commits, the test counts, the score of the production checks, the open items and the two file paths. Then say who does what next:
   - An engineer on this computer pushes the branch with the command in the file.
   - An engineer on another computer needs the `handoff/` folder. It holds the branch in one file, the PR text, and the test set.
   - After they answer, and again when users have it, run `/agentic-pm:handoff <slug>`.

   Do not push, also not when the user asks: give them the command to run. Then stop.

6. **Record the engineers' answer.** If the file already says `Answer: MERGED`, ask only: "Do users have it now? Since when?" Else ask: "What did the engineers say: merged, changes needed, or no answer yet? Who answered? If it is merged, do users have it, and since when?"
   - **No answer yet:** change nothing. Show the push command again.
   - **Merged:** `Answer: MERGED`, `status: answered`, the engineer's name and the date. `Live since:` is the day when users got it, `pending` while the switch is off, or `never` if nobody will turn it on. With a day, say when the KPIs can answer (the checker's next step has the date), and that `/agentic-pm:start` asks for the result from then on.
   - **Changes needed:** `Answer: CHANGES`, `status: answered`, the name, the date, and each comment under "Comments from engineers". Offer `/agentic-pm:develop <slug>`.

   Record only what the user tells you. Never fill in a name yourself. Run the checker.

7. **Update** `product/funnel.md` to match the files.
