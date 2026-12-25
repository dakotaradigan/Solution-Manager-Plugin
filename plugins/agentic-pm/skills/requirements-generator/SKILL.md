---
name: requirements-generator
description: Use when writing the stories, acceptance criteria and NFRs of a Product Slice from the chosen option, the Outcome Contract KPIs and the Evidence Pack findings.
user-invocable: false
---

# Requirements Generator

How spec-design-agent turns a chosen option into stories a developer and QA can work from.

## When to Use

- Synthesized problem statements exist and need to become actionable requirements
- User asks to "generate requirements", "write user stories", "define acceptance criteria"
- Moving from discovery/research phase to execution/build phase

## Output Artifacts

1. **User Stories** — As a [persona], I want [action], so that [outcome]. MoSCoW prioritized.
2. **Acceptance Criteria** — Given/When/Then format, happy path + edge cases.
3. **Non-Functional Requirements** — Performance, data quality, security, scalability. Only what's evidenced.
4. **Dependency Map** — Implementation ordering based on story dependencies.

## Key Principles

- Requirements trace to problem statements which trace to research. Full chain.
- Do not generate requirements for problems not surfaced in research.
- Flag assumptions explicitly.
- NFRs must be measurable (not "fast" but "< 200ms p95 latency").
- MoSCoW prioritization based on frequency and severity from research, not gut feel.

## In a Product Slice

- Each story is `### S-n Title`, written "As a ..., I want ..., so that ...".
- Each story has `- Traces to: KPI-n` and `- Evidence: E-n`, taken from the Outcome Contract and the Evidence Pack.
- Each story has 2 to 5 acceptance criteria as `- [ ] Given ..., when ..., then ...`. Include at least one edge case.
- Keep the slice small: the fewest stories that move the KPI. Put the rest under "Out of scope".

## Short path

When the caller starts from a ready spec or a small change, there is no Evidence Pack, Outcome Contract or Option Assessment. The slice holds what it needs from them. Add these three sections before the Epic, and set `upstream: []`:

```
## Short path

Product Lead's call: <the reason that the caller gives> (<name>, <YYYY-MM-DD>)

- **E-1** <one need from the source>
  - Proof: `<path>` "<exact words>"

## KPIs

| ID | Metric | Baseline | Target | By when | How measured |

## Guardrails

| ID | Metric | Limit |
```

- Every need in the source is a story, or a line under "Out of scope" with the reason. Do not drop one without a word.
- Take the numbers from the source. A baseline that it does not have is `unknown`.
- Do not add a need that the source does not have. Return each thing that you had to assume, so that the command can ask.
- A small change is often one story. Keep every other section, in one or two lines each.

## Test set

- Ask for each output: is there one right answer? If yes for all, write `n/a: <reason>`, and the acceptance tests are enough.
- AI answers, matches, rankings and files from outside always need a test set, because the input never looks the same twice.
- **Good means:** what a person who does this job would accept, in one sentence that two people would read the same way.
- **Target:** what users need, so that it beats what they do today. Take it from a finding, or say that it is a guess. 100% is almost never right: put the cases that may not fail under "Never".
- **Never:** what does damage, such as a number that disappears without a warning.
- **Judged by:** one person who does this job. The Product Lead if nobody is named.

## Measurement

- One row for each KPI that a story traces to, and one for each guardrail. Without the guardrail nobody sees the damage.
- Name the event or the field that a report can read, and what makes it happen. "Analytics" is not an answer.
- If it is `new`, an acceptance criterion says that it is recorded. An event holds an ID, never a name, an email or a number that identifies a person.

## Privacy and security

- List the data about people that the slice reads, stores or sends to another system. Take only what a story needs.
- Say who can see it, how long it stays, and how it is deleted. If a rule is not known, name the person who confirms it before the go-live.
- If there is none, write `- Personal data: none` and leave out the other two lines.

## Rollout

- **First:** a small group with a number, such as 5 people or 10% of new users.
- **Stop:** the number at which someone turns the switch off, and who does that. Take the limit of a guardrail.
- **Judge after:** how long until the numbers can answer. For a percentage, run
  `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/how_long.py <baseline> <target> <users per week> <% who get it first>`.
  For other numbers, 4 weeks is the least, and about 30 cases in each group. If that is later than the KPI's date, say so: the target or the group is too small.
