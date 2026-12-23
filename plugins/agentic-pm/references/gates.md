# Gates

Two human decisions control the funnel. Agents prepare the input. A person decides. An agent never writes a gate decision on its own.

## Gate A: "Product Lead says go"

- **When:** after the Product Slice is written, before any code.
- **Who decides:** the Product Lead.
- **Order:** Option Assessment (prototype-agent records `Chosen: O-n`) → Product Slice (spec-design-agent) → Gate A → development-agent.
- **Input:** `product-slice.md`, `option-assessment.md`, `outcome-contract.md`. Optional pre-read: a multi-perspective review.
- **Output:** `gate-a-decision.md` with `Decision: GO`, `NO-GO` or `REWORK`. An agent may prepare the file with `Decision: PENDING`. The chosen option must match the Option Assessment.
- **Effect:** GO lets development-agent start. REWORK sends the work back to spec-design-agent (slice) or prototype-agent (option): the first line under Conditions says `Rework: slice` or `Rework: option`. The file stays until that agent has done the rework, then it becomes `gate-a-decision-<n>.md`. NO-GO closes the feature, and roadmap-agent picks the next backlog item.

## Gate B: outcome review

- **When:** after release, once the KPIs in the Outcome Contract can be measured.
- **Who decides:** the Product Lead, on the analytics-agent's review.
- **Input:** `delivery-evidence.md`, `outcome-contract.md`, metric data.
- **Output:** `gate-b-review.md`. analytics-agent fills in the results and leaves `Decision: PENDING`. The Product Lead sets `CONTINUE`, `PIVOT` or `STOP` and signs "Decided by".
- **Precondition:** QA gave `Verdict: RELEASE` and a person merged and released it (`Merged by` names them). There is no Gate B after a HOLD.
- **Commands:** `/agentic-pm:analytics` prepares the review; `/agentic-pm:gate-b` presents it and records the person's answer. CONTINUE or PIVOT creates the next cycle folder.
- **Effect:** CONTINUE or PIVOT starts the next cycle in a new feature folder, `<feature-slug>-<n>`. STOP closes the feature. Either way, the learnings go back to research-agent. Metrics become the next source.

## Engineer decisions (not gates, but human)

- **Merge:** development-agent opens a draft PR and writes `delivery-evidence.md` with `Verdict: PENDING`. A human Engineer merges, only after RELEASE, and records their name under `Merged by`.
- **Release:** qa-agent gives a verdict. `RELEASE` needs a pass on every acceptance result, else `HOLD`. A human releases. Agents never deploy. A HOLD goes back to development-agent.
