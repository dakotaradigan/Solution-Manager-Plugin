---
name: agentic-pm:develop
description: Engineer lane. Run the development agent to build a Gate A GO slice on a local branch, behind a switch, with tests. Also runs the next round after a HOLD, ANOTHER-ROUND or CHANGES. Never pushes, merges or deploys.
allowed-tools: Read, Glob, Grep, Write, Edit, Bash, Agent, Skill
user-invocable: true
argument-hint: "[feature-slug]"
---

# Develop

Builds the approved Product Slice on a local branch and hands it to QA with `Verdict: PENDING`.

## Steps

1. **Load the rules.** Load the `operating-rules` skill.

2. **Pick the feature.** Use the slug from the arguments. Else list open features whose next step is `/agentic-pm:develop` (`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_handoffs.py --stages product/features`) and ask which one.

3. **Check the gate.** `gate-a-decision.md` must say `Decision: GO`, signed by a person, and the checker must pass. If not, say "No code before Gate A says GO" and suggest `/agentic-pm:gate-a <slug>`.

4. **Check where to build.** Read "Systems and code" in `product/team-context.md`. If it names no repository, ask whether the deliverable lives in a repository (and which) or under the feature's `build/` folder. Record the answer there. If the repository has changes outside `product/` that are not committed, say so and stop: they are the user's.

5. **Run the agent.** Launch the `agentic-pm:development-agent` agent with the slug and the repository. In a new round, say in one line what it will change: the failed results, the points from Gate B, or the engineers' comments.

6. **Show the result.** Print the branch and commit, the feature switch, the test counts, known issues, and the checker result.

7. **Next step.** Offer `/agentic-pm:qa <slug>`. The branch stays on this computer.
