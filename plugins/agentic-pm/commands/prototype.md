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

4. **Run the agent.** Launch the `agentic-pm:prototype-agent` agent with the slug. It builds the prototypes, scores the options and proposes one, with `status: draft`. If `option-assessment.md` is already there as a draft, skip this step and confirm that draft. But if the user brings results of a user test, run the agent with them.

5. **Show the proposal.** Print the comparison table, the proposed option, each close call, the prototype folders (with how to open each), and the checker result.

6. **Confirm with the Product Lead.** You ask this, because an agent cannot ask a person. Ask them to try the prototypes first. Then ask: "Go with O-n, choose another option, or test with users first?" For a test, show the people, the tasks and the pass mark from `prototypes/test-plan.md`, and stop. The user runs this command again with the notes. Else put the answer in the file (`Chosen:` and why). If they choose another option for a reason that no score has, add `Product Lead's call: <their reason> (<name>, <date>)`. If they change an estimate, write "Product Lead" behind it, as in `/agentic-pm:roadmap`. Run the checker again, and set `status: handed-off` only after an answer.

7. **Next step.** Offer `/agentic-pm:spec <slug>`.
