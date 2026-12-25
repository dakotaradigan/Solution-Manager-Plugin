---
name: agentic-pm:help
description: Show the Agentic-PM commands in order, the lanes, the gates and the files.
allowed-tools: Read
user-invocable: true
---

# Help

Print this guide as it is. Then offer `/agentic-pm:start`.

```
Agentic-PM 3.0.0-beta.1
Agents research, build and test. Your team decides. Engineers push and go live.

NEW HERE?  Run /agentic-pm:start. It always knows the next step.

THE STEPS, IN ORDER                                        WRITES
  0  /agentic-pm:analytics   Read your numbers (optional)  Metrics baseline
  1  /agentic-pm:research    Read your files and the web   Evidence Pack
  2  /agentic-pm:roadmap     Set KPIs, score the backlog   Outcome Contract
  3  /agentic-pm:prototype   Try 2 to 4 options            Option Assessment
  4  /agentic-pm:spec        Write stories and design      Product Slice
  ◆  /agentic-pm:gate-a      You decide: GO, REWORK, NO-GO
  5  /agentic-pm:develop     Build it, improve in rounds   Code, tests, scores
  6  /agentic-pm:qa          Check it for production       Delivery evidence, score
  ◆  /agentic-pm:gate-b      You decide: HAND-OFF, ANOTHER-ROUND, PIVOT, STOP
  7  /agentic-pm:handoff     Pack the branch               PR text, handoff file
  ◆  An engineer pushes, reviews, merges and goes live
  ◆  Did the KPIs move? /agentic-pm:start asks when they can answer

SHORT PATH
  A spec that is ready, or a small change that you decided? Start at step 4:
  /agentic-pm:spec <name> <file, link or the change in words>

ANY TIME
  /agentic-pm:start    The next step for each feature
  /agentic-pm:status   All features, and a check of every file
  /agentic-pm:status <feature>   One page about it, to share
  /agentic-pm:roadmap  Without a feature: now, next and later for all of them
  /agentic-pm:setup    Use your company's own skills and data

WHO DECIDES
  Product Lead   steps 0, 1, 2, 3, both gates and the result
  Architect      step 4
  Engineer       steps 5, 6 and 7, the push, the merge and the go-live
  One person can hold all three lanes.

SAFETY
  Agents never decide a gate, and never push, merge or deploy.
  A finding without a proof does not pass. A GO is for one version of the files.

FILES
  product/team-context.md            your team, KPIs, repositories and skills
  product/funnel.md                  all features at a glance
  product/roadmap.md                 now, next and later, with your changes
  product/features/<feature>/        the files each step writes
```
