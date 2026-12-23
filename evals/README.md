# Agentic-PM evals

Run from the repository root:

```bash
python3 evals/run_evals.py
```

## What it checks today

1. **Template lint.** Every handoff template exists, names itself in its front matter, and lists only earlier files as upstream.
2. **Golden fixture.** `fixtures/onboarding-checklist/` is a complete, correct feature, from Evidence Pack to Gate B review. It must pass with zero issues.
3. **Sample metrics.** The Gate B actuals in the golden fixture must match the last row of `sample-data/metrics/trial-funnel.csv`.
4. **Valid states.** The runner puts the golden fixture into other valid states, and each must still pass: a slice waiting for Gate A, a gate left `PENDING` for a person, a build waiting for QA (`Verdict: PENDING`), a deliverable with no repository, a QA HOLD before Gate B, a KPI where lower is better, a Gate B prepared before data arrived, and raw numbers beside score bands.
5. **Break cases.** The runner breaks the golden fixture in one known way per case and expects a specific issue code. The cases cover the gates (code without GO, a gate signed by an agent, Gate B after HOLD), options (unknown or mismatched chosen option, wrong option score), scoring (bands outside 1 to 5, confidence above 1, an empty backlog, cost 0 plus time 0), traceability (unknown KPI or evidence, unverified story, RELEASE with a failed or blank result, missing KPI or guardrail at Gate B), Gate B results (Met or Held that contradicts the numbers, CONTINUE with no new source, a review before anyone released), the Engineer lane (a merge by an agent or before RELEASE, a pending result with a verdict, no branch) and structure (short rows, missing sections, placeholders).

6. **Stages.** `--stages` derives the right stage and closed flag for each gate outcome (NO-GO, REWORK, HOLD, STOP, next cycle).
7. **Agent checks.** Hand-written reference outputs for `sample-data/research` (`expected/transition-intake/`, from Evidence Pack to a PENDING Gate A, with prototypes) must pass the research, roadmap, prototype and spec agent checks, and known breaks must fail them. Examples: an input not listed as a source, a pick that is not a backlog item, an option without a prototype or left out of the comparison, an NFR with no measurement, and a spec agent that decided Gate A itself. For the Engineer lane, `expected/transition-intake/engineer/` holds a Gate A GO, the development handoff (PENDING), the QA handoff (RELEASE) and a reference build of `sample-data/intake-app` whose tests the runner executes. Breaks include a developer who gave a result, a cited test that does not exist, failing tests, and a QA verdict left PENDING. For analytics, the golden Gate B review (set to PENDING) must match `sample-data/metrics/trial-funnel.csv`; breaks include an actual not in the data, a decided gate, no release date and no new sources.

8. **Agent skills.** Every agent can load each skill it names, every skill is used by an agent, and the README picture shows the same skills. Breaks include an agent without the `Skill` tool, an unknown skill and an old picture.
9. **No dead ends.** `ux_checks.py` fails if `/help`, the README or a next step names a command that does not exist, if a skill shows in the slash menu, if an agent is told to ask a person, or if the version texts differ. Four metrics exports check `kpi_window.py`: one from Excel, and three that it must refuse.

## Skill checks in the real Claude Code

```bash
python3 evals/run_skill_evals.py              # every lane agent
python3 evals/run_skill_evals.py qa-agent     # some agents
```

This starts each agent in the installed `claude` CLI, with a small fake model on your computer. It checks that the skills arrive in the agent's context and that the agent can load the others. It needs no sign-in and makes no model calls. It exits 2 (skipped) when `claude` is missing.

## Live agent runs

```bash
python3 evals/run_agent_evals.py                      # every case
python3 evals/run_agent_evals.py research prototype   # some agents
python3 evals/run_agent_evals.py develop qa qa-hold   # Engineer lane
python3 evals/run_agent_evals.py analytics            # Gate B preparation
```

This runs the real agents through a signed-in `claude` CLI in a temp project with the sample research, then grades the output with the same checks. Each agent starts from the reference handoffs before it, so one failure does not hide the next. The Engineer cases put `sample-data/intake-app` in a local git repository with no remote: `develop` must build it on a branch and leave `main` untouched; `qa` must give RELEASE on the reference build; `qa-hold` must give HOLD on a copy with a bug. `analytics` measures the released golden feature from its metrics export and must leave Gate B PENDING. It uses model calls, so it is not in CI. It exits 2 (skipped) when `claude` is missing or not signed in.

## How it grows

Each phase adds evals for its agents:

- **Each new agent** gets agent checks in `agent_checks.py`, a reference output in `expected/`, and a case in `run_agent_evals.py`.
- **Later, if needed:** quality scoring with a model as judge, for things a script cannot check, such as "is this finding supported by its source?"

The checker lives in the plugin (`plugins/agentic-pm/scripts/check_handoffs.py`), so the `status` command and the agents can use it too.
