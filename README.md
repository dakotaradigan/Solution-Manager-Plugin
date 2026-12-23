# Agentic-PM

Agents handle the research and the backlog. Your team decides what to build.

Agentic-PM is a [Claude Code](https://claude.com/claude-code) plugin for agentic product management in any domain. Seven agents work in three lanes. Each lane belongs to the person who decides: Product Lead, Architect, Engineer. Agents hand work to each other through files. Two human gates control what gets built (Gate A, on the finished Product Slice) and what continues (Gate B, on the measured outcome). Agents never sign a gate, merge or deploy.

## One feature over time

Time runs down the page. Each step hands a file to the next one.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="diagrams/images/workflow-over-time-dark.svg">
    <img src="diagrams/images/workflow-over-time-light.svg" width="560" alt="One feature over time. Research, Roadmap and Prototype run in the Product Lead lane. Spec &amp; design runs in the Architect lane. The Product Lead decides Gate A. After GO, Development and QA run in the Engineer lane, and a person merges and releases. Analytics measures the result and the Product Lead decides Gate B. CONTINUE or PIVOT starts the next cycle at Research.">
  </picture>
</p>

## Install

In your terminal:

```bash
claude plugin marketplace add https://github.com/dakotaradigan/Agentic-PM
claude plugin install agentic-pm@agentic-pm
```

Then start Claude Code in your project folder. If it is already open, run `/reload-plugins`. The handoff checker needs Python 3.9 or later.

## Your first feature

1. Put your notes in a `research/` folder: interviews, survey results, tickets, metrics. Text, Markdown and CSV files work.
2. Run `/agentic-pm:start`. It sets up a `product/` folder and asks what you want to work on.
3. Say yes to the next step. Each step ends with one, so you never need to remember a command.

You confirm the KPIs, the option and both gates. Stop at any time: `/agentic-pm:start` finds your place again from the files.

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
    <img src="diagrams/images/steps-and-skills-light.svg" width="560" alt="The seven steps in order, with the command, the skills and the output of each. 1 Research writes the Evidence Pack. 2 Roadmap writes the Outcome Contract. 3 Prototype writes the Option Assessment. 4 Spec &amp; design writes the Product Slice. Then Gate A. 5 Development writes code, tests and a draft PR. 6 QA writes the delivery evidence. Then a person merges and releases. 7 Analytics writes the Gate B review. Then Gate B.">
  </picture>
</p>

## What each decision does

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="diagrams/images/decisions-dark.svg">
    <img src="diagrams/images/decisions-light.svg" width="560" alt="Gate A, Product Lead: GO starts Development, REWORK goes back to Spec &amp; design or Prototype, NO-GO closes the feature. QA verdict: RELEASE lets an Engineer merge and release, HOLD goes back to Development. Gate B, Product Lead: CONTINUE or PIVOT starts the next cycle at Research, STOP closes the feature.">
  </picture>
</p>

## What is in this repository

| Path | What it is |
|------|------------|
| [`plugins/agentic-pm/`](plugins/agentic-pm/README.md) | The plugin: commands, agents, skills, handoff templates and the handoff checker. Start with its README. |
| [`diagrams/`](diagrams/README.md) | The pictures above, plus lanes, funnel, gate states and traceability as Mermaid diagrams. |
| [`evals/`](evals/README.md) | The eval harness. `python3 evals/run_evals.py` runs in CI; `evals/run_skill_evals.py` checks that each agent gets its skills. `evals/run_agent_evals.py` runs the agents live. |
| `sample-data/` | Research notes, a metrics export and a tiny app to try every lane on. |

## License

MIT
