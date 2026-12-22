# Agentic-PM

Agents handle the research and the backlog. Your team decides what to build.

Agentic-PM is a [Claude Code](https://claude.com/claude-code) plugin for agentic product management in any domain. Seven agents work in three lanes. Each lane belongs to the person who decides: Product Lead, Architect, Engineer. Agents hand work to each other through files. Two human gates control what gets built (Gate A, on the finished Product Slice) and what continues (Gate B, on the measured outcome). Agents never sign a gate, merge or deploy.

```mermaid
flowchart LR
    R["Research"] -- "Evidence Pack" --> RM["Roadmap"]
    RM -- "Outcome Contract" --> P["Prototype"]
    P -- "Option Assessment" --> S["Spec & design"]
    S -- "Product Slice" --> GA{{"Gate A"}}
    GA -- "GO" --> D["Development"]
    D -- "Code, tests, draft PR" --> Q["QA"]
    Q -- "Delivery evidence" --> A["Analytics"]
    A --> GB{{"Gate B"}}
    GB -. "next source" .-> R
```

## Install

```bash
claude plugin marketplace add https://github.com/dakotaradigan/Agentic-PM
claude plugin install agentic-pm@agentic-pm
claude plugin enable agentic-pm@agentic-pm
# Restart Claude Code
```

Then run `/agentic-pm:start`.

## Update

```bash
claude plugin marketplace update agentic-pm
claude plugin update agentic-pm@agentic-pm
```

## What is in this repository

| Path | What it is |
|------|------------|
| [`plugins/agentic-pm/`](plugins/agentic-pm/README.md) | The plugin: commands, agents, skills, handoff templates and the handoff checker. Start with its README. |
| [`diagrams/`](diagrams/README.md) | Lanes, funnel, gate states and traceability as Mermaid diagrams. |
| [`evals/`](evals/README.md) | The eval harness. `python3 evals/run_evals.py` runs in CI; `evals/run_agent_evals.py` runs the agents live. |
| `sample-data/` | Research notes, a metrics export and a tiny app to try every lane on. |

## License

MIT
