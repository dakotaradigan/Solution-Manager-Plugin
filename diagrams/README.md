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
        A["Analytics agent<br/><i>decides: Baseline</i>"]
    end
    subgraph AR["Architect lane: architecture and specifications"]
        S["Spec & design agent<br/><i>decides: Spec + design</i>"]
    end
    subgraph EN["Engineer lane: builds, tests and goes live"]
        D["Development agent<br/><i>prepares: Build</i>"]
        Q["QA agent<br/><i>decides: QA verdict</i>"]
        ENG(["Engineers<br/><i>decide: push, merge, go-live</i>"])
    end

    R -- "Evidence Pack" --> RM
    RM -- "Outcome Contract" --> P
    P -- "Option Assessment" --> S
    SP(["Ready spec or small change"]) -. "short path" .-> S
    S -- "Product Slice" --> GA{{"Gate A<br/>Product Lead says go"}}
    GA -- "GO" --> D
    D -- "Local branch, tests" --> Q
    Q -- "Delivery evidence" --> GB{{"Gate B<br/>Do engineers get it?<br/>Product Lead decides"}}
    GB -- "HAND-OFF" --> ENG
    GB -- "ANOTHER-ROUND" --> D
    ENG -- "New metrics" --> A
    A -. "Metrics baseline" .-> R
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
    BUILD --> GB{{"Gate B<br/>do engineers get it?"}}
    GB --> LIVE["Engineers<br/>push, review, go live"]
    LIVE --> MEAS["Measure<br/>conversion · retention · LTV"]
    MEAS -. "metrics become the next source" .-> S6
```

Scoring that shrinks the funnel:

| Criterion | Question |
|-----------|----------|
| Reach | Which share of the users that the KPI counts does it touch? |
| Value | How far does it move the KPI for each of them, on the way from baseline to target? |
| Confidence | How strong is the evidence for these two? |
| Cost | What does it take to build and run it (people, agents, infrastructure)? |
| Time to market | How soon do users see it, and how soon do we learn whether it worked? |

`Score = Reach x Value x Confidence / (Cost + Time to market)`

## 3. Gates and feature stages

```mermaid
stateDiagram-v2
    [*] --> sensed: research-agent writes Evidence Pack
    sensed --> framed: roadmap-agent writes Outcome Contract
    framed --> compared: prototype-agent writes Option Assessment (Chosen O-n)
    compared --> defined: spec-design-agent writes Product Slice
    [*] --> defined: short path, from a ready spec or a small change
    defined --> gate_a: Decision PENDING
    state gate_a <<choice>>
    gate_a --> building: GO
    gate_a --> compared: REWORK slice
    gate_a --> framed: REWORK option
    gate_a --> closed: NO-GO
    building --> gate_a: the approved files change
    building --> qa: development-agent builds on a local branch, Verdict PENDING
    state qa <<choice>>
    qa --> verified: READY, every result pass
    qa --> building: HOLD
    verified --> gate_b: Decision PENDING
    state gate_b <<choice>>
    gate_b --> handoff: HAND-OFF
    gate_b --> building: ANOTHER-ROUND
    gate_b --> sensed: PIVOT, next cycle folder
    gate_b --> closed: STOP
    handoff --> with_engineers: branch packed, PR text written
    state answer <<choice>>
    with_engineers --> answer: engineers push, review and go live
    answer --> live: MERGED, and users have it
    answer --> building: CHANGES
    live --> closed: the KPIs can answer, and the work is done
    live --> sensed: the work goes on, next cycle folder
    closed --> [*]
```

Only a person moves a gate out of PENDING. Agents never write a gate file, and never push, merge or deploy. A live feature closes when the Product Lead has seen its result.

## 4. Traceability: what the checker enforces

```mermaid
flowchart TB
    E["Evidence Pack<br/>E-1, E-2 ... each with a proof from its source"] --> OC["Outcome Contract<br/>KPI-n, G-n, scored backlog citing E-n"]
    OC --> OA["Option Assessment<br/>O-n scored, Chosen: O-n"]
    OA --> PS["Product Slice<br/>S-n traces to KPI-n and E-n"]
    PS --> GA["Gate A decision<br/>same O-n, signed by a person, GO for this version"]
    GA --> DE["Delivery evidence<br/>a result for every S-n, READY only if all pass, at a named commit"]
    DE --> GB["Gate B decision<br/>signed by a person, HAND-OFF"]
    GB --> EH["Engineering handoff<br/>the same commit, PR text, engineers' answer"]
    EH --> MB["Metrics baseline of the next cycle<br/>a result for every KPI-n and G-n"]
```

`plugins/agentic-pm/scripts/check_handoffs.py` checks these links, and `content_rules.py` checks the content. `evals/run_evals.py` proves it catches each kind of break.
