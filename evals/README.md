# Agentic-PM evals

Run from the repository root:

```bash
python3 evals/run_evals.py
```

## What it checks today

1. **Template lint.** Every handoff template exists, names itself in its front matter, and lists only earlier files as upstream.
2. **Golden fixture.** `fixtures/onboarding-checklist/` is a complete, correct feature, from Evidence Pack to the engineers' answer. `fixtures/onboarding-checklist-2/` is the start of its next cycle. Both must pass with zero issues. `nonsense/make-it-better/` is the opposite: every file is there and every score adds up, but it says nothing. It must fail.
3. **Metrics baseline.** The numbers in the next cycle's baseline must match `sample-data/metrics/trial-funnel.csv`. Breaks include a result that contradicts the range, a target called met after two weeks, a range that is narrower than the data, a KPI of the last cycle left out, and a target that is easier than the contract.
4. **Valid states.** The runner puts the golden fixture into other valid states, and each must still pass: a slice waiting for Gate A, a gate left `PENDING` for a person, a build waiting for QA (`Verdict: PENDING`), a deliverable with no repository, a QA HOLD before Gate B, another round, a PIVOT, a build that waits for engineers, engineers who ask for changes, raw numbers beside score bands, the Product Lead's own numbers and own pick, and a cost that nobody confirmed yet.
5. **Break cases.** The runner breaks the golden fixture in one known way per case and expects a specific issue code. The cases cover the gates (code without GO, a gate signed by an agent, Gate B after HOLD), options (unknown or mismatched chosen option, wrong option score), scoring (bands outside 1 to 5, confidence above 1, an empty backlog, cost 0 plus time 0, a reach that no finding has, a Value band that does not fit its KPI move, a close call that nobody mentions, the Product Lead's own number with the confidence of data, a pick for an own reason without a name), traceability (unknown KPI or evidence, unverified story, READY with a failed or blank result), the Engineer lane (a pending result with a verdict, no branch, commit or feature switch), the handoff (without HAND-OFF, of a commit that QA did not verify, without a PR text, an agent who answers for the engineers), the content (a quote that nobody said, a wrong number, a KPI in words, an empty prototype, a criterion that QA cannot test, a KPI or a guardrail that nothing records, a rollout that nothing stops, a cost that the score does not know, a slice that changed after GO) and structure (short rows, missing sections, placeholders).

   **Short path and summary.** `expected/invite-reminder/` is a small change that starts at the slice. It must pass alone and all the way to the merge. Breaks include a short path that nobody signed, a need that the request does not have, and a slice that has a contract too. `expected/summary.md` is a one-page summary of the golden fixture. Breaks include a number that no file has, a page that is older than the files, and a page with IDs.

6. **Stages.** `--stages` derives the right stage and closed flag for each gate outcome (NO-GO, REWORK, HOLD, ANOTHER-ROUND, PIVOT, STOP, MERGED, CHANGES), and for a feature after its go-live: too early, the KPIs can answer, done, or never switched on. The runner sets today's date to 2027-01-10.
7. **Agent checks.** Hand-written reference outputs for `sample-data/research` (`expected/transition-intake/`, from Evidence Pack to Product Slice, with prototypes) must pass the research, roadmap, prototype and spec agent checks, and known breaks must fail them. Examples: an input that the pack does not name, a test plan without a pass mark, a pick that is not a backlog item, an option left out of the comparison, an agent that signs a number for the Product Lead, and a spec agent that wrote a gate file. For the Engineer lane, `expected/transition-intake/engineer/` holds a Gate A GO, the development handoff (PENDING), the QA handoff (READY) and a reference build of `sample-data/intake-app` whose tests the runner executes. Breaks include a developer who gave a result, a cited test that does not exist, failing tests, and a QA verdict left PENDING. For the test set, breaks include READY below the target, a score of an older build, a case that must always pass and fails, and outputs that only an agent read. For the production checks, breaks include a check left out, a pass without a proof, an open check that nobody takes, and a score that is too good.

8. **Agent skills.** Every agent can load each skill it names and knows the step whose company skills it must load, every skill is used by an agent, and the README picture shows the same skills. Breaks include an agent without the `Skill` tool, an unknown skill and an old picture.
9. **Company skills.** A skill that the team lists for a step must be named in that step's file and in the PR text. An old project without a list still passes.
10. **No dead ends.** `ux_checks.py` fails if `/help`, the README or a next step names a command that does not exist, if a skill shows in the slash menu, if an agent is told to ask a person, or if the version texts differ. Ten metrics exports check `kpi_window.py`: six that it must read correctly, such as one good week and a very small count, and four that it must refuse. One case checks `how_long.py`.
11. **Scripts.** `script_checks.py` runs the plugin's scripts on small made-up git projects. A new round keeps the old files. An engineer can fetch the verified branch from the bundle and push it. A handoff is refused before Gate B or when the branch moved after QA. The push block gives the right answer for a table of 82 commands, and it stops only our agents and the helpers that they start. No agent can write a gate file, and the development agent cannot look at the held-back cases.
12. **Files.** `source_checks.py` makes a small Word, PowerPoint, Excel, PDF, web and CSV file, and checks the text that comes out. It also checks a scan, a recording, a locked file and a computer without a PDF reader. The PDF case needs `pdftotext`. Without it, only the "no PDF reader" case runs.
13. **Roadmap.** `roadmap_checks.py` runs `roadmap.py` on projects made from the sample features. `expected/roadmap.md` must be what the script makes today. A feature that is being built stays in Now, a merged one is shown as shipped until someone checked its KPIs, a feature on the short path is in Now without a score, and the Product Lead's changes win and stay.
14. **Test set and rounds.** `round_checks.py` builds the sample again in four rounds, in a git repository. The log must be the one in `expected/transition-intake/engineer/test-set/`: the score goes up, and one bad change is undone. Small builds check the rest: one case in three is held back, a change that only fits the known cases is undone, three rounds with no gain stop the work, an output that is wrong once in three runs fails, and a person's mark wins over the agent's.

15. **Production checks.** `production_check_cases.py` runs the checks on the sample build in a git repository. The score must be the one in `expected/transition-intake/engineer/production-checks.md`. A planted key stays open, lowers the score, stops READY and stops the handoff, also when an agent changes the row to "pass". A password, debug output and a new package are found, and made-up values are not. A new commit starts the checks again.

## Skill checks in the real Claude Code

```bash
python3 evals/run_skill_evals.py              # every lane agent
python3 evals/run_skill_evals.py qa-agent     # some agents
```

This starts each agent in the installed `claude` CLI, with a small fake model on your computer. It checks that the skills arrive in the agent's context, that the agent can load the others and the sample company skills (one from the project folder, one from another plugin), and that the plugin's hook stops a `git push` from the agent and from a helper that it starts, and a GO in a gate file. It also checks that the development agent cannot read the held-back cases, and that the others can. It needs no sign-in and makes no model calls. It exits 2 (skipped) when `claude` is missing.

## Live agent runs

```bash
python3 evals/run_agent_evals.py                      # every case
python3 evals/run_agent_evals.py research prototype   # some agents
python3 evals/run_agent_evals.py develop qa qa-hold qa-key handoff
python3 evals/run_agent_evals.py analytics
```

This runs the real agents through a signed-in `claude` CLI in a temp project with the sample research, then grades the output with the same checks. Each agent starts from the reference handoffs before it, so one failure does not hide the next. The research case gets one Word file, and one recording that it must report. The Engineer cases put `sample-data/intake-app` in a local git repository with a local remote, and list the sample company skills: `develop` must build it on a branch, follow `acme-code-style`, leave `main` untouched and push nothing; `qa` must give READY on the reference build; `qa-hold` must give HOLD on a copy with a bug, and `qa-key` on a copy with a key in the code; `handoff` must pack the branch and write the PR text without a push. `analytics` compares the golden feature's targets with its metrics export and starts the next cycle. It uses model calls, so it is not in CI. It exits 2 (skipped) when `claude` is missing or not signed in.

## How it grows

Each phase adds evals for its agents:

- **Each new agent** gets agent checks in `agent_checks.py`, a reference output in `expected/`, and a case in `run_agent_evals.py`.
- **Next:** run the live cases with a real model. A script checks that a quote exists. Only a model or a person can say if it supports the finding.

The checker lives in the plugin (`plugins/agentic-pm/scripts/check_handoffs.py`), so the `status` command and the agents can use it too.
