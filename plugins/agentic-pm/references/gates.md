# Gates

Two human decisions control the funnel. Agents prepare the input. A person decides. An agent never writes a gate decision on its own.

## Gate A: "Product Lead says go"

- **When:** after the Option Assessment, before any spec or build work.
- **Who decides:** the Product Lead.
- **Input:** `option-assessment.md`, `outcome-contract.md`. Optional pre-read: a multi-perspective review.
- **Output:** `gate-a-decision.md` with `Decision: GO`, `NO-GO` or `REWORK`.
- **Effect:** GO lets spec-design-agent and development-agent start. NO-GO stops the feature. REWORK sends it back to prototype-agent or roadmap-agent.

## Gate B: outcome review

- **When:** after release, once the KPIs in the Outcome Contract can be measured.
- **Who decides:** the Product Lead, on the analytics-agent's review.
- **Input:** `delivery-evidence.md`, `outcome-contract.md`, metric data.
- **Output:** `gate-b-review.md` with `Decision: CONTINUE`, `PIVOT` or `STOP`.
- **Effect:** the learnings and new sources go back to research-agent. Metrics become the next source.

## Engineer decisions (not gates, but human)

- **Merge:** development-agent opens a draft PR. A human Engineer merges.
- **Release:** qa-agent gives a verdict (`RELEASE` or `HOLD`). A human releases. Agents never deploy.
