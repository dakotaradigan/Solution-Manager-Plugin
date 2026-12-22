---
name: agentic-pm:help
description: Show the Agentic-PM lanes, agents, handoffs, gates and commands.
allowed-tools: Read
user-invocable: true
---

# Help

Load the `operating-rules` skill, then print this guide.

```
Agentic-PM 2.0.0-alpha.5
Agents handle the research and the backlog. Your team decides what to build.

COMMANDS
  /agentic-pm:start    Start here. Finds the next step for each feature.
  /agentic-pm:status   Funnel view plus a check of every handoff file.
  /agentic-pm:research Product Lead: build a feature's Evidence Pack.
  /agentic-pm:roadmap  Product Lead: KPIs, scored backlog, Outcome Contract.
  /agentic-pm:prototype Product Lead: prototype and score options, choose one.
  /agentic-pm:spec     Architect: write the Product Slice, prepare Gate A.
  /agentic-pm:gate-a   Product Lead decides GO / NO-GO / REWORK on the slice.
  /agentic-pm:develop  Engineer: build on a branch, tests, draft PR.
  /agentic-pm:qa       Engineer: verify the build, RELEASE or HOLD.
  /agentic-pm:analytics Product Lead: measure KPIs after release, prepare Gate B.
  /agentic-pm:gate-b   Product Lead decides CONTINUE / PIVOT / STOP.
  /agentic-pm:help     This guide.

LANES AND AGENTS                          DECIDES               WRITES
  Product Lead
    research-agent         ready          Sources               Evidence Pack
    roadmap-agent          ready          Priorities            Outcome Contract
    prototype-agent        ready          Option                Option Assessment
    analytics-agent        ready          Prepares Gate B       Gate B review (PENDING)
  Architect
    spec-design-agent      ready          Spec + design         Product Slice
  Engineer
    development-agent      ready          Prepares Merge        Code, tests, draft PR
    qa-agent               ready          Prepares Release      Delivery evidence

GATES (a human decides)
  Gate A   after the Product Slice, before code   GO / NO-GO / REWORK
  Gate B   after a person released (needs RELEASE) CONTINUE / PIVOT / STOP
  Agents may prepare a gate file with Decision: PENDING. Only a person decides.
  Agents never merge or deploy. A person merges the PR and releases.

FLOW
  Evidence Pack -> Outcome Contract -> Option Assessment -> Product Slice
  -> Gate A -> code + Delivery evidence -> Gate B -> next cycle

SCORING
  Score = Value x Confidence / (Cost + Time to market)

FILES
  product/funnel.md
  product/features/<feature>/<handoff files>
```

Point the user to the diagrams in the repository's `diagrams/` folder for the full flow.
