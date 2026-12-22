---
name: agentic-pm:prototype
description: Product Lead lane. Run the prototype agent to build a quick prototype for each option, score them, and record the chosen option in the Option Assessment.
allowed-tools: Read, Glob, Grep, Write, Edit, Bash, Agent
user-invocable: true
argument-hint: "[feature-slug]"
---

# Prototype

Turns an Outcome Contract's picked feature into compared, prototyped options and one chosen option.

## Steps

1. **Load the rules.** Load the `operating-rules` skill.

2. **Pick the feature.** Use the slug from the arguments. Else list open features whose last file is `outcome-contract.md`, or whose Gate A said REWORK on the option (`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_handoffs.py --stages product/features`), and ask which one.

3. **Check the input.** `outcome-contract.md` must exist and pass the checker. If not, suggest `/agentic-pm:roadmap <slug>`.

4. **Run the agent.** Launch the `agentic-pm:prototype-agent` agent with the slug. It builds the prototypes, scores the options and asks the Product Lead to confirm the choice.

5. **Show the result.** Print the comparison table, the chosen option, the prototype folders (with how to open each), and the checker result.

6. **Next step.** Suggest `/agentic-pm:spec <slug>`.
