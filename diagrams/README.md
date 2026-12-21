# Agentic-PM diagrams

GitHub renders these Mermaid diagrams. Edit them as text in this file.

## 1. Agentic product workflow: lanes, agents and handoffs

Each agent sits in the lane of the person who decides. The labels on the arrows are the handoff files.

```mermaid
flowchart LR
    subgraph PL["Product Lead lane: research, roadmap and backlog"]
        direction LR
        R["Research agent<br/><i>decides: Sources</i>"]
        RM["Roadmap agent<br/><i>decides: Priorities</i>"]
        P["Prototype agent<br/><i>decides: Option</i>"]
        A["Analytics agent<br/><i>decides: Continue / pivot / stop</i>"]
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
    P -- "Option Assessment" --> GA{{"Gate A<br/>Product Lead says go"}}
    GA -- "GO" --> S
    S -- "Product Slice" --> D
    D -- "Code, tests, draft PR" --> Q
    Q -- "Delivery evidence" --> A
    A --> GB{{"Gate B<br/>Outcome review"}}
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
    framed --> compared: prototype-agent writes Option Assessment
    compared --> gate_a
    state gate_a <<choice>>
    gate_a --> defined: GO
    gate_a --> framed: REWORK
    gate_a --> closed: NO-GO
    defined --> building: spec-design-agent writes Product Slice
    building --> verified: human merges, qa-agent writes Delivery evidence
    verified --> measuring: human releases
    measuring --> gate_b
    state gate_b <<choice>>
    gate_b --> sensed: CONTINUE or PIVOT, learnings feed research
    gate_b --> closed: STOP
    closed --> [*]
```

## 4. Traceability: what the checker enforces

```mermaid
flowchart TB
    E["Evidence Pack<br/>E-1, E-2 ..."] --> OC["Outcome Contract<br/>KPI-1 ... and backlog items citing E-n"]
    OC --> OA["Option Assessment<br/>O-1, O-2 ..."]
    OA --> GA["Gate A decision<br/>Decision: GO"]
    GA --> PS["Product Slice<br/>S-n traces to KPI-n and E-n"]
    PS --> DE["Delivery evidence<br/>a result for every S-n"]
    DE --> GB["Gate B review<br/>a result for every KPI-n"]
```

`plugins/agentic-pm/scripts/check_handoffs.py` checks these links. `evals/run_evals.py` proves it catches each kind of break.

## 5. Rollout plan

```mermaid
flowchart LR
    P0["Phase 0-1<br/>Contracts, gates,<br/>scoring, evals"] --> P2["Phase 2<br/>Research +<br/>Roadmap agents"]
    P2 --> P3["Phase 3<br/>Prototype, Gate A,<br/>Spec & design"]
    P3 --> P4["Phase 4<br/>Development +<br/>QA agents"]
    P4 --> P5["Phase 5<br/>Analytics +<br/>Gate B"]
    P5 --> P6["Phase 6<br/>Delete v1,<br/>release 2.0.0"]
```
