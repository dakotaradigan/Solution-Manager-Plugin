# Agentic-PM

Agents handle the research and the backlog. Your team decides what to build.

Agentic-PM is a Claude Code plugin for agentic product management in any domain. Seven agents work in three lanes. Each lane belongs to the person who decides: Product Lead, Architect, Engineer. Agents hand work to each other through files. Two human gates control what gets built (Gate A, on the finished Product Slice) and what continues (Gate B, on the measured outcome). Agents never sign a gate, merge or deploy.

> **Status: 2.0.0-alpha.1 preview.** The handoff templates, gates, scoring and checker are ready. The agents arrive in phases. See the [rollout plan](../../diagrams/README.md#5-rollout-plan).

## How it works

```mermaid
flowchart LR
    R["Research agent"] -- "Evidence Pack" --> RM["Roadmap agent"]
    RM -- "Outcome Contract" --> P["Prototype agent"]
    P -- "Option Assessment" --> S["Spec & design agent"]
    S -- "Product Slice" --> GA{{"Gate A"}}
    GA -- "GO" --> D["Development agent"]
    D -- "Code, tests, draft PR" --> Q["QA agent"]
    Q -- "Delivery evidence" --> A["Analytics agent"]
    A --> GB{{"Gate B"}}
    GB -. "metrics become the next source" .-> R
```

More diagrams: [diagrams/README.md](../../diagrams/README.md).

## Commands

| Command | What it does |
|---------|--------------|
| `/agentic-pm:start` | Start here. Finds the next step for each feature. |
| `/agentic-pm:status` | Funnel view plus a check of every handoff file. |
| `/agentic-pm:help` | Lanes, agents, gates and commands. |

## Install

```bash
claude plugin marketplace add https://github.com/dakotaradigan/Solution-Manager-Plugin
claude plugin install agentic-pm@solution-manager-plugin
claude plugin enable agentic-pm@solution-manager-plugin
# Restart Claude Code
```

## Set up for your team

Run `/agentic-pm:start`. On first run it creates `product/` in your project with a funnel file and a team context file. Fill in the lane owners, your north-star KPIs, and (optional) your own scoring bands.

## Check your handoffs

```bash
python3 plugins/agentic-pm/scripts/check_handoffs.py product/features/<feature-slug>
```
