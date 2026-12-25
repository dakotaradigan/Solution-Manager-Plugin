---
name: agentic-pm:qa
description: Engineer lane. Run the QA agent to verify a build against every acceptance criterion and NFR, do the production checks, and give the verdict READY or HOLD. The Product Lead then decides at Gate B.
allowed-tools: Read, Glob, Grep, Write, Edit, Bash, Agent, Skill
user-invocable: true
argument-hint: "[feature-slug]"
---

# QA

Verifies the build and gives the verdict.

## Steps

1. **Load the rules.** Load the `operating-rules` skill.

2. **Pick the feature.** Use the slug from the arguments. Else list open features whose `delivery-evidence.md` says `Verdict: PENDING`, and ask which one.

3. **Check the input.** `delivery-evidence.md` must exist with `Verdict: PENDING`. If it says READY, and the branch has newer commits than the one it names or the checker says `NO_PRODUCTION_CHECKS`, QA must run again. Say why, and after a yes run:
   ```
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/new_round.py product/features/<slug> --recheck
   ```
   It keeps the old results and Gate B decision as a record, and QA starts again. In any other case, show the next step from the checker and stop.

4. **Run the agent.** Launch the `agentic-pm:qa-agent` agent with the slug.

5. **Show the result.** Print the verdict, the acceptance results table, the test counts, the test set scores, the score of the production checks with each open one and its owner, known issues, and the checker result.

6. **Next step.**
   - READY: offer `/agentic-pm:gate-b <slug>` for the Product Lead.
   - HOLD: offer `/agentic-pm:develop <slug>` to fix the listed items.
