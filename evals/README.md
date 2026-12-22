# Agentic-PM evals

Run from the repository root:

```bash
python3 evals/run_evals.py
```

## What it checks today

1. **Template lint.** Every handoff template exists, names itself in its front matter, and lists only earlier files as upstream.
2. **Golden fixture.** `fixtures/onboarding-checklist/` is a complete, correct feature, from Evidence Pack to Gate B review. It must pass with zero issues.
3. **Sample metrics.** The Gate B actuals in the golden fixture must match the last row of `sample-data/metrics/trial-funnel.csv`.
4. **Valid states.** The runner puts the golden fixture into other valid states, and each must still pass: a slice waiting for Gate A, a gate left `PENDING` for a person, a QA HOLD before Gate B, and raw numbers beside score bands.
5. **Break cases.** The runner breaks the golden fixture in one known way per case and expects a specific issue code. The cases cover the gates (code without GO, a gate signed by an agent, Gate B after HOLD), options (unknown or mismatched chosen option, wrong option score), scoring (bands outside 1 to 5, confidence above 1, an empty backlog, cost 0 plus time 0), traceability (unknown KPI or evidence, unverified story, RELEASE with a failed or blank result, missing KPI or guardrail at Gate B) and structure (short rows, missing sections, placeholders).

6. **Stages.** `--stages` derives the right stage and closed flag for each gate outcome (NO-GO, REWORK, HOLD, STOP, next cycle).
7. **Agent checks.** Hand-written reference outputs for `sample-data/research` (`expected/transition-intake/`) must pass the research and roadmap agent checks, and known breaks must fail them (an input not listed as a source, a missing source path, an unused source, a pick that is not a backlog item, too few items).

## Live agent runs

```bash
python3 evals/run_agent_evals.py            # research and roadmap
python3 evals/run_agent_evals.py research   # one agent
```

This runs the real agents through a signed-in `claude` CLI in a temp project with the sample research, then grades the output with the same checks. It uses model calls, so it is not in CI. It exits 2 (skipped) when `claude` is missing or not signed in.

## How it grows

Each phase adds evals for its agents:

- **Each new agent** gets agent checks in `agent_checks.py`, a reference output in `expected/`, and a case in `run_agent_evals.py`.
- **Later, if needed:** quality scoring with a model as judge, for things a script cannot check, such as "is this finding supported by its source?"

The checker lives in the plugin (`plugins/agentic-pm/scripts/check_handoffs.py`), so the `status` command and the agents can use it too.
