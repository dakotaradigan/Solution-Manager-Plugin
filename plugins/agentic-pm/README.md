# Agentic-PM

Agents handle the research and the backlog. Your team decides what to build.

Agentic-PM is a Claude Code plugin for agentic product management in any domain. Seven agents work in three lanes. Each lane belongs to the person who decides: Product Lead, Architect, Engineer. Agents hand work to each other through files. Two human gates control what gets built (Gate A, on the finished Product Slice) and what continues (Gate B, on the measured outcome). Agents never sign a gate, merge or deploy.

> **Status: 2.0.0-alpha.3 preview.** Ready: the research, roadmap, prototype and spec & design agents, Gate A, handoff templates, scoring and checker. Development, QA, analytics and Gate B arrive in phases 4 and 5. See the [rollout plan](../../diagrams/README.md#5-rollout-plan).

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
| `/agentic-pm:research` | Product Lead: build a feature's Evidence Pack from your inputs. |
| `/agentic-pm:roadmap` | Product Lead: KPIs, a scored backlog and the Outcome Contract. |
| `/agentic-pm:prototype` | Product Lead: prototype and score options, record the chosen one. |
| `/agentic-pm:spec` | Architect: write the Product Slice and prepare Gate A. |
| `/agentic-pm:gate-a` | Product Lead: decide GO, NO-GO or REWORK on the slice. |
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

## Try it on sample data

```bash
mkdir try-agentic-pm && cd try-agentic-pm
cp -r ../Solution-Manager-Plugin/sample-data/research research
# in Claude Code:
/agentic-pm:research transition-intake research/
/agentic-pm:roadmap transition-intake
/agentic-pm:prototype transition-intake
/agentic-pm:spec transition-intake
/agentic-pm:gate-a transition-intake
```

Compare your output with `evals/expected/transition-intake/`.

## Check your handoffs

```bash
python3 plugins/agentic-pm/scripts/check_handoffs.py product/features/<feature-slug>
```
