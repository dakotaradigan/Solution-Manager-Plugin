---
name: agentic-pm:help
description: Show the Agentic-PM lanes, agents, handoffs, gates and commands.
allowed-tools: Read
user-invocable: true
---

# Help

Print this guide.

```
Agentic-PM 2.0.0-alpha.1
Agents handle the research and the backlog. Your team decides what to build.

COMMANDS
  /agentic-pm:start    Start here. Finds the next step for each feature.
  /agentic-pm:status   Funnel view plus a check of every handoff file.
  /agentic-pm:help     This guide.

LANES AND AGENTS                          DECIDES               WRITES
  Product Lead
    research-agent         (phase 2)      Sources               Evidence Pack
    roadmap-agent          (phase 2)      Priorities            Outcome Contract
    prototype-agent        (phase 3)      Option                Option Assessment
    analytics-agent        (phase 5)      Continue/pivot/stop   Gate B review
  Architect
    spec-design-agent      (phase 3)      Spec + design         Product Slice
  Engineer
    development-agent      (phase 4)      Merge (human)         Code, tests, draft PR
    qa-agent               (phase 4)      Release (human)       Delivery evidence

GATES (a human decides)
  Gate A   after the Option Assessment   GO / NO-GO / REWORK
  Gate B   after release                 CONTINUE / PIVOT / STOP

SCORING
  Score = Value x Confidence / (Cost + Time to market)

FILES
  product/funnel.md
  product/features/<feature>/<handoff files>
```

Point the user to the diagrams in the repository's `diagrams/` folder for the full flow.
