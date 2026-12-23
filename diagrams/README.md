# Agentic-PM diagrams

GitHub renders these Mermaid diagrams. Edit them as text in this file.

The pictures in the main README are in `images/`, in a light and a dark version. To change them, edit `build_images.py`, then run `python3 diagrams/build_images.py`.

## 1. Agentic product workflow: lanes, agents and handoffs

Each agent sits in the lane of the person who decides. The labels on the arrows are the handoff files.

```mermaid
flowchart LR
    subgraph PL["Product Lead lane: research, roadmap and backlog"]
        direction LR
        R["Research agent<br/><i>decides: Sources</i>"]
        RM["Roadmap agent<br/><i>decides: Priorities</i>"]
        P["Prototype agent<br/><i>decides: Option</i>"]
        A["Analytics agent<br/><i>prepares: Outcome review</i>"]
    end
    subgraph AR["Architect lane: architecture and specifications"]
        S["Spec & design agent<br/><i>decides: Spec + design</i>"]
    end
    subgraph EN["Engineer lane: builds, tests and ships"]
        D["Development agent<br/><i>Merge: human</i>"]
        Q["QA agent<br/><i>Release: human</i>"]
    end

    R -- "Evidence Pack" --> RM
    RM -- "Outcome Contract" --> P
    P -- "Option Assessment" --> S
    S -- "Product Slice" --> GA{{"Gate A<br/>Product Lead says go"}}
    GA -- "GO" --> D
    D -- "Code, tests, draft PR" --> Q
    Q -- "Delivery evidence" --> A
    A --> GB{{"Gate B<br/>Outcome review<br/>Product Lead decides"}}
    GB -. "metrics become the next source" .-> R
```

## 2. How ideas become shipped features: the funnel

```mermaid
flowchart LR
    subgraph SRC["Sources: sense"]
        S1["Goals & initiatives"]
        S2["Market research"]
        S3["Customers"]
        S4["Development"]
        S5["Analytics"]
        S6["Product metrics"]
    end
    subgraph BL["Backlog: frame"]
        B["Strategic bet<br/>Roadmap item<br/>Customer request<br/>Tech debt<br/>Analytics finding"]
    end
    subgraph CA["Candidates: compare"]
        C["Feature · cost · time · value"]
    end
    subgraph PK["Prioritised: picked"]
        F["Feature 1"]
    end
    SRC --> BL --> CA --> PK
    F --> DEF["Define<br/>Product Slice = Epic, stories, acceptances"]
    DEF --> GA{{"Gate A<br/>decision record"}}
    GA --> BUILD["Build<br/>agentic production line"]
    BUILD --> MEAS["Measure<br/>conversion · retention · LTV"]
    MEAS --> GB{{"Gate B<br/>outcome review"}}
    GB -. "metrics become the next source" .-> S6
```

Scoring that shrinks the funnel:

| Criterion | Question |
|-----------|----------|
| Cost | What does it take to build and run it (people, agents, infrastructure)? |
| Time to market | How soon do users see it, and how soon do we learn whether it worked? |
| Value | Expected move in the metrics: conversion up, LTV up, churn down, strategic fit |

`Score = Value x Confidence / (Cost + Time to market)`

## 3. Gates and feature stages

```mermaid
stateDiagram-v2
    [*] --> sensed: research-agent writes Evidence Pack
    sensed --> framed: roadmap-agent writes Outcome Contract
    framed --> compared: prototype-agent writes Option Assessment (Chosen O-n)
    compared --> defined: spec-design-agent writes Product Slice
    defined --> gate_a: Decision PENDING
    state gate_a <<choice>>
    gate_a --> building: GO
    gate_a --> defined: REWORK slice
    gate_a --> compared: REWORK option
    gate_a --> closed: NO-GO
    building --> qa: development-agent opens draft PR, Verdict PENDING
    state qa <<choice>>
    qa --> verified: RELEASE, every result pass
    qa --> building: HOLD
    verified --> measuring: human merges and releases
    measuring --> gate_b: analytics-agent writes review, Decision PENDING
    state gate_b <<choice>>
    gate_b --> sensed: CONTINUE or PIVOT, next cycle folder
    gate_b --> closed: STOP
    closed --> [*]
```

Only a person moves a gate out of PENDING. Agents never merge or deploy.

## 4. Traceability: what the checker enforces

```mermaid
flowchart TB
    E["Evidence Pack<br/>E-1, E-2 ..."] --> OC["Outcome Contract<br/>KPI-n, G-n, scored backlog citing E-n"]
    OC --> OA["Option Assessment<br/>O-n scored, Chosen: O-n"]
    OA --> PS["Product Slice<br/>S-n traces to KPI-n and E-n"]
    PS --> GA["Gate A decision<br/>same O-n, signed by a person, GO"]
    GA --> DE["Delivery evidence<br/>a result for every S-n, RELEASE only if all pass"]
    DE --> GB["Gate B review<br/>a result for every KPI-n and G-n, signed by a person"]
```

`plugins/agentic-pm/scripts/check_handoffs.py` checks these links. `evals/run_evals.py` proves it catches each kind of break.

## 5. Rollout plan

```mermaid
flowchart LR
    P0["Phase 0-1 ✓<br/>Contracts, gates,<br/>scoring, evals"] --> P2["Phase 2 ✓<br/>Research +<br/>Roadmap agents"]
    P2 --> P3["Phase 3 ✓<br/>Prototype,<br/>Spec & design, Gate A"]
    P3 --> P4["Phase 4 ✓<br/>Development +<br/>QA agents"]
    P4 --> P5["Phase 5 ✓<br/>Analytics +<br/>Gate B"]
    P5 --> P6["Phase 6 ✓<br/>Old plugin removed,<br/>2.0.0 released"]
```
