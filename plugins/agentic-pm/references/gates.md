# Gates

Two human decisions control the funnel. Agents prepare the input. A person decides. An agent never writes a gate decision on its own.

## Gate A: "Product Lead says go"

- **When:** after the Product Slice is written, before any code.
- **Who decides:** the Product Lead.
- **Order:** Option Assessment (prototype-agent records `Chosen: O-n`) → Product Slice (spec-design-agent) → Gate A → development-agent.
- **Input:** `product-slice.md`, `option-assessment.md`, `outcome-contract.md`, and a check of every claim in them. Optional pre-read: a multi-perspective review.
- **Output:** `gate-a-decision.md` with `Decision: GO`, `NO-GO` or `REWORK`. Only the command writes this file, after a person answers. The chosen option must match the Option Assessment.
- **Short path:** for a ready spec or a small change, the slice is the only input file. It says who skipped research, backlog and options, and why. The person at the gate sees that first.
- **Effect:** GO lets development-agent start on a local branch. It approves one version of the three input files. If one of them changes later, the Product Lead decides again. REWORK sends the work back to spec-design-agent (slice) or prototype-agent (option): the first line under Conditions says `Rework: slice` or `Rework: option`. The file stays until that agent has done the rework, then it becomes `gate-a-decision-<n>.md`. NO-GO closes the feature, and roadmap-agent picks the next backlog item.

## Gate B: "Engineers get it"

- **When:** after QA gives `Verdict: READY`, before engineers see the build.
- **Who decides:** the Product Lead.
- **Input:** `delivery-evidence.md`, `production-checks.md`, `test-set/rounds.md` if there is one, `outcome-contract.md`, and the build itself. The KPIs are not measured yet, because nothing is live.
- **Output:** `gate-b-decision.md` with `Decision: HAND-OFF`, `ANOTHER-ROUND`, `PIVOT` or `STOP`. Only the command writes this file, after a person answers.
- **Effect:**
  - HAND-OFF: `/agentic-pm:handoff` packs the branch for engineers.
  - ANOTHER-ROUND: development-agent improves what "What to change" lists, on the same branch. Then QA and Gate B again.
  - PIVOT: the next cycle starts at research in a new feature folder, `<feature-slug>-<n>`.
  - STOP: the feature closes. The learnings become sources for new research.

## Engineer decisions (not gates, but human)

- **Push, review, merge and go live:** an engineer does this, their own way. No agent pushes, opens a PR, merges or deploys. The feature switch is off by default, so a merge changes nothing for users until an engineer turns it on.
- **Answer:** `engineering-handoff.md` records what they said. `MERGED` keeps the feature open until its result is known. `CHANGES` starts a new round with their comments.

## Rounds

HOLD, ANOTHER-ROUND and CHANGES all lead to a new round on the same branch. development-agent does the work and then archives the files of the last round as `<file>-<n>` (`scripts/new_round.py`). Nothing is deleted.

With a test set, development also improves the build in small rounds before QA: one change, all cases again, keep or undo. `test-set/rounds.md` is the log. These rounds need no gate.

## After a go-live

A merge is not the end. The engineering handoff records the day when users got the feature. "Judge after" in the Product Slice says how long the numbers need. From that day, `/agentic-pm:start` asks if the KPIs moved, until someone looks.

`/agentic-pm:analytics` compares the new numbers with the targets in `metrics-baseline.md`, in the folder of the next cycle. Then the Product Lead says if the work is done or goes on. If it goes on, research-agent uses that file as a source.
