---
name: agentic-pm:qa
description: Engineer lane. Run the QA agent to verify a build against every acceptance criterion and NFR, and give the release verdict (RELEASE or HOLD). A person merges and releases.
allowed-tools: Read, Glob, Grep, Write, Edit, Bash, Agent
user-invocable: true
argument-hint: "[feature-slug]"
---

# QA

Verifies the build and gives the release verdict.

## Steps

1. **Load the rules.** Load the `operating-rules` skill.

2. **Pick the feature.** Use the slug from the arguments. Else list open features whose `delivery-evidence.md` says `Verdict: PENDING`, and ask which one.

3. **Check the input.** `delivery-evidence.md` must exist with `Verdict: PENDING`. If not, suggest `/agentic-pm:develop <slug>`.

4. **Run the agent.** Launch the `agentic-pm:qa-agent` agent with the slug.

5. **Show the result.** Print the verdict, the acceptance results table, the test counts, known issues, and the checker result.

6. **Next step.**
   - RELEASE: "A person reviews and merges the PR, then releases. Record the name under `Merged by`." Then `/agentic-pm:analytics <slug>` once there is data.
   - HOLD: suggest `/agentic-pm:develop <slug>` to fix the listed items.
