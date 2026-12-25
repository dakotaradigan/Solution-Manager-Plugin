# Agentic-PM

Agents research, build and test. Your team decides. Engineers push and go live.

Agentic-PM is a [Claude Code](https://claude.com/claude-code) plugin for agentic product management in any domain. Seven agents work in three lanes. Each lane belongs to the person who decides: Product Lead, Architect, Engineer. Agents hand work to each other through files. Two human gates control what gets built (Gate A, on the finished Product Slice) and what engineers get (Gate B, on the finished build). Agents never sign a gate, and never push, merge or deploy.

## One feature over time

Time runs down the page. Each step hands a file to the next one.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="diagrams/images/workflow-over-time-dark.svg">
    <img src="diagrams/images/workflow-over-time-light.svg" width="560" alt="One feature over time. Research, Roadmap and Prototype run in the Product Lead lane. Spec &amp; design runs in the Architect lane. The Product Lead decides Gate A. After GO, Development and QA run in the Engineer lane. The Product Lead decides Gate B. After HAND-OFF, engineers push the branch, review it and go live. Analytics says if the KPIs moved. Then the feature is done, or the next cycle starts at Research.">
  </picture>
</p>

## What engineers get

- One local branch with the complete feature, one commit for each story, and a test for each acceptance criterion.
- For AI answers, matches and files from outside: a [test set](plugins/agentic-pm/README.md#a-test-set-and-rounds-that-make-the-build-better) with its scores, and what we tried to make them better.
- The feature is off by default, so a merge changes nothing for users.
- [Production checks](plugins/agentic-pm/README.md#production-checks) with a score, such as "14 of 16 checks pass". Each open one has a reason and an owner.
- A PR description with a go-live guide, the test results, the known issues, and the exact commands to push it.
- The same branch in one file, if the engineer works on another computer.

Engineers push, review, merge and go live their own way. If they ask for changes, their comments start a new round. After the go-live, `/agentic-pm:start` asks if the KPIs moved, on the day when they can answer.

## Install

In your terminal:

```bash
claude plugin marketplace add https://github.com/dakotaradigan/Agentic-PM
claude plugin install agentic-pm@agentic-pm
```

Then start Claude Code in your project folder. If it is already open, run `/reload-plugins`. The handoff checker needs Python 3.9 or later.

## Your first feature

1. Put your notes in a `research/` folder: interviews, survey results, tickets, metrics. Text, CSV, Word, PowerPoint, Excel and PDF files work.
2. Run `/agentic-pm:start`. It sets up a `product/` folder and asks what you want to work on.
3. Say yes to the next step. Each step ends with one, so you never need to remember a command.

A spec that is ready, or a small change? Tell `/agentic-pm:start`, and it takes the [short path](plugins/agentic-pm/README.md#short-path-a-small-change-or-a-spec-that-is-ready). To tell others about a feature, run `/agentic-pm:status <feature>` for one page to share.

You confirm the KPIs, the option, the cost and both gates. At the end, your engineers get a finished branch with tests and the text for the PR. Stop at any time: `/agentic-pm:start` finds your place again from the files.

Your company has its own Claude skills, or data in Datadog, Jira or Notion? Run `/agentic-pm:setup`, and the agents [use them](plugins/agentic-pm/README.md#use-your-companys-skills-and-data).

No notes yet? [Try it on sample data](plugins/agentic-pm/README.md#try-it-on-sample-data).

## Update

```bash
claude plugin marketplace update agentic-pm
claude plugin update agentic-pm@agentic-pm
```

Then run `/reload-plugins` or restart Claude Code.

## Steps and skills

Each step has one command. The command starts an agent, and the agent loads the skills it needs.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="diagrams/images/steps-and-skills-dark.svg">
    <img src="diagrams/images/steps-and-skills-light.svg" width="560" alt="The seven steps in order, with the command, the skills and the output of each. 1 Research writes the Evidence Pack. 2 Roadmap writes the Outcome Contract. 3 Prototype writes the Option Assessment. 4 Spec &amp; design writes the Product Slice. Then Gate A. 5 Development writes code and tests on a local branch, and improves it in rounds against a test set. 6 QA does the production checks, and writes the delivery evidence and the score. Then Gate B, and the handoff to engineers. 7 Analytics says if the KPIs moved, in the metrics baseline.">
  </picture>
</p>

## What each decision does

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="diagrams/images/decisions-dark.svg">
    <img src="diagrams/images/decisions-light.svg" width="560" alt="Gate A, Product Lead: GO starts Development, REWORK goes back to Spec &amp; design or Prototype, NO-GO closes the feature. QA verdict: READY moves on to Gate B, HOLD goes back to Development. Gate B, Product Lead: HAND-OFF gives the branch to engineers, ANOTHER-ROUND goes back to Development, PIVOT starts the next cycle at Research, STOP closes the feature. Engineers: MERGED means live, and the feature closes when its result is known. CHANGES goes back to Development.">
  </picture>
</p>

## What is in this repository

| Path | What it is |
|------|------------|
| [`plugins/agentic-pm/`](plugins/agentic-pm/README.md) | The plugin: commands, agents, skills, handoff templates and the handoff checker. Start with its README. |
| [`diagrams/`](diagrams/README.md) | The pictures above, plus lanes, funnel, gate states and traceability as Mermaid diagrams. |
| [`evals/`](evals/README.md) | The eval harness. `python3 evals/run_evals.py` runs in CI; `evals/run_skill_evals.py` checks that each agent gets its skills. `evals/run_agent_evals.py` runs the agents live. |
| `sample-data/` | Research notes, a metrics export, a tiny app and sample company skills to try every lane on. |

## License

[MIT](LICENSE)
