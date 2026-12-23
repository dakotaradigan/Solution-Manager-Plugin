---
name: agentic-pm:help
description: Show the Agentic-PM commands in order, the lanes, the gates and the files.
allowed-tools: Read
user-invocable: true
---

# Help

Print this guide as it is. Then offer `/agentic-pm:start`.

```
Agentic-PM 2.0.2
Agents handle the research and the backlog. Your team decides what to build.

NEW HERE?  Run /agentic-pm:start. It always knows the next step.

THE STEPS, IN ORDER                                        WRITES
  1  /agentic-pm:research    Find the evidence             Evidence Pack
  2  /agentic-pm:roadmap     Set KPIs, score the backlog   Outcome Contract
  3  /agentic-pm:prototype   Try 2 to 4 options            Option Assessment
  4  /agentic-pm:spec        Write stories and design      Product Slice
  ◆  /agentic-pm:gate-a      You decide: GO, REWORK, NO-GO
  5  /agentic-pm:develop     Build on a branch, with tests Code, tests, draft PR
  6  /agentic-pm:qa          Check every criterion         Delivery evidence
  ◆  A person merges and releases
  7  /agentic-pm:analytics   Measure every KPI             Gate B review
  ◆  /agentic-pm:gate-b      You decide: CONTINUE, PIVOT, STOP

ANY TIME
  /agentic-pm:start    The next step for each feature
  /agentic-pm:status   All features, and a check of every file

WHO DECIDES
  Product Lead   steps 1, 2, 3, 7 and both gates
  Architect      step 4
  Engineer       steps 5 and 6, the merge and the release
  One person can hold all three lanes.

SAFETY
  Agents never decide a gate, never merge and never deploy.

FILES
  product/team-context.md            your team, KPIs and repositories
  product/funnel.md                  all features at a glance
  product/features/<feature>/        the files each step writes
```
