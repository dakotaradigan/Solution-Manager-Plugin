# Agentic-PM evals

Run from the repository root:

```bash
python3 evals/run_evals.py
```

## What it checks today

1. **Template lint.** Every handoff template exists and names itself in its front matter.
2. **Golden fixture.** `fixtures/onboarding-checklist/` is a complete, correct feature, from Evidence Pack to Gate B review. It must pass with zero issues.
3. **Break cases.** The runner copies the golden fixture, breaks it in one known way, and expects a specific issue code. Examples: build work without Gate A, a story that traces to an unknown KPI, wrong score math, a story QA did not verify.

## How it grows

Each phase adds evals for its agents:

- **Phase 2 onward:** run an agent on a fixed input (for example `sample-data/research/`), save its handoff file under `evals/runs/<agent>/`, and run the same checker on it. An agent passes when its output has zero issues.
- **Later, if needed:** quality scoring with a model as judge, for things a script cannot check, such as "is this finding supported by its source?"

The checker lives in the plugin (`plugins/agentic-pm/scripts/check_handoffs.py`) so the `status` command and the agents can use it too.
