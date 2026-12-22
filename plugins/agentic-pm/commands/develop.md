---
name: agentic-pm:develop
description: Engineer lane. Run the development agent to build a Gate A GO slice on a branch with tests, open a draft PR, and hand delivery evidence to QA. Never merges or deploys.
allowed-tools: Read, Glob, Grep, Write, Edit, Bash, Agent
user-invocable: true
argument-hint: "[feature-slug]"
---

# Develop

Builds the approved Product Slice on a branch and hands it to QA with `Verdict: PENDING`.

## Steps

1. **Load the rules.** Load the `operating-rules` skill.

2. **Pick the feature.** Use the slug from the arguments. Else list open features whose Gate A is GO with no delivery evidence, or whose QA verdict is HOLD (`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_handoffs.py --stages product/features`), and ask which one.

3. **Check the gate.** `gate-a-decision.md` must say `Decision: GO`, signed by a person, and the checker must pass. If not, say "No code before Gate A says GO" and suggest `/agentic-pm:gate-a <slug>`.

4. **Check where to build.** Read "Systems and code" in `product/team-context.md`. If it names no repository, ask whether the deliverable lives in a repository (and which) or under the feature's `build/` folder.

5. **Run the agent.** Launch the `agentic-pm:development-agent` agent with the slug and the repository.

6. **Show the result.** Print the branch, the draft PR link, the test counts, the acceptance rows (all `pending`), known issues, and the checker result.

7. **Next step.** Suggest `/agentic-pm:qa <slug>`. Remind the user that the PR stays a draft and only a person merges.
