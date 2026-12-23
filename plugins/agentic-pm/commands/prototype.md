---
name: agentic-pm:prototype
description: Product Lead lane. Run the prototype agent to build a quick prototype for each option, score them, and record the chosen option in the Option Assessment.
allowed-tools: Read, Glob, Grep, Write, Edit, Bash, Agent, Skill
user-invocable: true
argument-hint: "[feature-slug]"
---

# Prototype

Turns an Outcome Contract's picked feature into compared, prototyped options and one chosen option.

## Steps

1. **Load the rules.** Load the `operating-rules` skill.

2. **Pick the feature.** Use the slug from the arguments. Else list open features at stage `framed` (`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_handoffs.py --stages product/features`) and ask which one. A Gate A REWORK on the option is at this stage too.

3. **Check the input.** `outcome-contract.md` must exist, pass the checker, and not be a draft. If not, suggest `/agentic-pm:roadmap <slug>`.

4. **Run the agent.** Launch the `agentic-pm:prototype-agent` agent with the slug. It builds the prototypes, scores the options and proposes one, with `status: draft`. If `option-assessment.md` is already there as a draft, skip this step and confirm that draft.

5. **Show the proposal.** Print the comparison table, the proposed option, the prototype folders (with how to open each), and the checker result.

6. **Confirm with the Product Lead.** You ask this, because an agent cannot ask a person. Ask them to try the prototypes first. Then ask: "Go with O-n, or choose another option?" Put the answer in the file (`Chosen:` and why), run the checker again, and set `status: handed-off` only after an answer.

7. **Next step.** Offer `/agentic-pm:spec <slug>`.
