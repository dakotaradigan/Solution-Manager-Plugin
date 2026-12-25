# Changelog

## 3.0.0-beta.1 (2026-12-25)

QA checks a build for production and gives it a score. All parts of 3.0 are now there.

### Added
- **Production checks.** 18 checks for function, AI quality, security, load, operations, data and release. `/agentic-pm:qa` writes `production-checks.md` with a score, such as "14 of 16 checks pass (87%)".
- **Honest open items.** A check that nobody could run is open, never passed. Each open check has a reason and a person who takes it. An open check that an agent can fix is a HOLD.
- **A script behind it.** It looks for keys, passwords and debug output in the new code, and looks up each test that the agent names as a proof. The handoff refuses a branch with a key in it.
- **A go-live guide in the PR text.** What must be ready, how to turn it on, what to watch, how to undo it, and what to do when something fails.

### Changed
- `READY` needs the production checks. Gate B shows the score and what is open.

### Is a feature already in progress?
Run `/agentic-pm:status` after the update.

## 3.0.0-alpha.10 (2026-12-25)

The build is tested on many cases and gets better in rounds.

### Added
- **Test set.** For AI answers, matches and files from outside, the Product Slice says what a good output is, the target, what may never happen, and who judges. Gate A shows it. If each criterion has one right answer, the section says so in one line.
- **Cases.** In `/agentic-pm:develop`, the QA agent writes 20 to 50 cases from your research, and made-up ones. You add your own. One in three is held back, and a hook hides those from the agent that builds.
- **Improvement rounds.** Each round makes one change and runs all cases again. A script says keep or undo. A change is undone if it does not help, if the held-back cases get worse, or if a case that must always pass fails. It stops at the target or after three rounds.
- **A page to read outputs.** When no script can judge an output, a person reads it and presses P or F. The log says how often the agent gave the same mark.
- **Promptfoo, HALO and evals-skills.** One command writes a Promptfoo config from your cases. The new `test-set` skill says how to use the others. None is needed.

### Changed
- `READY` needs the target of the test set, on the commit that QA checked.
- Gate B, the PR text and the `handoff/` folder have the scores and the cases.

### Is a feature already in progress?
Run `/agentic-pm:status` after the update.

## 3.0.0-alpha.9 (2026-12-25)

Small work takes a short path, and each feature has one page to share.

### Added
- **Short path.** `/agentic-pm:spec <name> <file, link or words>` starts from a spec that is ready, or from a small change that you already decided. It skips research, the backlog and the options. The Product Slice then holds the KPI, the guardrail and an exact quote for each need. You say why it can skip these steps, and Gate A shows that first. The gates, the build and QA stay the same. On the roadmap, the feature is in Now and has no score.
- **One page to share.** `/agentic-pm:status <feature>` writes `summary.md` for people who do not know the plugin. A check refuses a number that is not in the feature's files, IDs such as KPI-1, and more than 350 words. An old page never stops the work on the feature.

### Is a feature already in progress?
It needs nothing.

## 3.0.0-alpha.8 (2026-12-25)

A feature stays open until you know its result, and the Product Lead's own judgment has a place in the files.

### Added
- **Did it work?** A merge does not close a feature. `/agentic-pm:handoff` records the day when users got it. `/agentic-pm:start` and `/agentic-pm:status` show the day when the KPIs can answer, and ask for the result from then on. The roadmap shows the feature as shipped until someone looks. After `/agentic-pm:analytics`, you say if the work is done or goes on.
- **Your own numbers.** `/agentic-pm:roadmap` asks if the reach and the change fit what you know. Write `60% (Product Lead)` for a number that you know and no file has. It allows a Confidence of 0.5 at most: more than a guess, less than data.
- **Your own pick.** Choose an item with a lower score, for a reason such as compliance or strategy. The file keeps the reason, the name and the date.
- **A cost before Gate A.** The Product Slice has a Cost section: what it takes to build and run, how long, and who confirmed it. `/agentic-pm:spec` asks for a person who knows the code. If the cost differs from the one in the score, the score changes too. If that puts another option near or ahead, you choose again.

### Changed
- `MERGED` starts the new stage `live`. Before, it closed the feature.

### Is a feature already in progress?
Run `/agentic-pm:status` after the update. It says if a spec needs a cost, and if a merged feature needs its go-live date. A build in progress needs nothing.

## 3.0.0-alpha.7 (2026-12-25)

The spec says what happens after the go-live, and the metrics say how sure they are.

### Added
- **Three short sections in the Product Slice.** Measurement: the event or field that records each KPI and each guardrail. Privacy and security: the personal data, who can see it, and how long it stays. Rollout: who gets the feature first, what stops it, and when the numbers can answer. Gate A shows the rollout and the personal data. The PR text takes its go-live steps from there.
- **How long to wait.** `scripts/how_long.py` computes how many weeks a rollout needs. Example: to see 8% become 11% with 410 trials a week, half of them in the first group, you need 6 weeks.
- QA makes each new event happen and looks at what is recorded. A KPI that is not recorded is a HOLD.

### Changed
- **Honest ranges.** `scripts/kpi_window.py` gives the range of each number, and says "up", "down", "can be chance" or "too early". It compares the mean of up to 12 periods. Before, one week could decide if a target was met.
- **Met can be "too early".** It is "yes" or "no" only when the whole range is on one side of the target.

### Is a feature already in progress?
Run `/agentic-pm:status` after the update. It says if a spec needs the new sections. A feature with a GO needs nothing.

## 3.0.0-alpha.6 (2026-12-25)

The score counts how many users an item reaches, and one roadmap shows all features.

### Added
- **A roadmap for all features.** Run `/agentic-pm:roadmap` without a feature. It puts the open features and the ideas that nobody started in one table: now, next, later and not doing, each with the result that you can expect. `scripts/roadmap.py` makes `product/roadmap.md` from the features' own files. You say what to move and why, and it keeps your reasons. "Features at the same time" in `product/team-context.md` says how many fit in Now.
- **Reach.** The score is now Reach x Value x Confidence / (Cost + Time to market). Reach is the share of the users that the KPI counts. It needs a finding with that number, or it is marked as a guess, with low confidence.
- **Close calls.** When another score is at least 75% of the score of the pick, the file must say so, and why the pick wins.

### Changed
- **Value has a meaning.** A Value band says how much of the way from baseline to target an item goes, for each user that it reaches: `4 (KPI-1 -2 days)`. The checker computes the band.
- The sample feature is scored again. The wash-sale check and the restriction checks are now low, because they protect compliance and not speed. The file says so.

### Fixed
- A new feature that starts from another feature's backlog also gets the saved sources. Without them its proofs did not pass.

### Is a feature already in progress?
Run `/agentic-pm:status` after the update. It says if a score needs the new numbers. A feature with a GO needs nothing.

## 3.0.0-alpha.5 (2026-12-24)

Research reads the files that teams really have, looks at your competitors, and helps you ask people.

### Added
- **More file types.** `scripts/sources.py` reads Word, PowerPoint, Excel, PDF and web pages. It saves a text copy in the feature's `sources/` folder, or a CSV file for each Excel sheet, so that the checker can look up each quote and number. It names each file that it cannot read.
- **Competitors.** Choose the web in `/agentic-pm:research`. A new skill, `competitor-research`, learns your company and its market first, then compares how up to five competitors solve the problem. `product/team-context.md` keeps your company, the products it works with and its competitors, so you confirm them once. A quote must come from a saved page, not from a search result.
- **Interviews and user tests.** A new skill, `user-research`. Research puts the riskiest gap first and writes `interview-guide.md` when only people can close it. The prototype step writes `prototypes/test-plan.md`, with a pass mark that is set before the test.

### Changed
- The checker refuses an input that nobody read, a web page that nobody saved, a competitor with no proven finding, and a chosen option with no user test and no plan for one.
- `scripts/facts.py` also reads a CSV file with semicolons or tabs, or with a title above the table.

### Is a feature already in progress?
Run `/agentic-pm:status` after the update. It says what the new checks miss in that feature, and which command adds it. A new feature needs nothing.

## 3.0.0-alpha.4 (2026-12-23)

The plugin refuses product work that looks complete and says nothing.

### Added
- **Proofs.** Each finding in an Evidence Pack has the exact words or a computed number from each source. The checker looks them up again. `scripts/facts.py` computes a count, a share, a mean or a median from a CSV file.
- **Content rules** (`scripts/content_rules.py`). The checker refuses a KPI without a number and a date, more confidence than the evidence allows, an option with nothing to try, a user test without notes, a criterion that QA cannot test, and a design that does not record its KPIs.
- **A GO is for one version.** If the contract, the option or the slice changes after a GO, Gate A opens again.
- Before Gate A, `evidence-gap-check` checks each claim and shows the Product Lead the ones that do not hold.

### Changed
- Agents can no longer write a gate file. Before, a rule said so. Now the hook stops it. `/agentic-pm:gate-a` creates the file, not the spec agent.
- One scale for confidence: low 0.25, medium 0.5, high 0.75, and 1 only with measured effect. Two skills had different scales.
- The sample feature (`evals/expected/transition-intake`) is new: a made-up request log that the checker can compute from, KPIs that the design can measure, a prototype that works, and a build that never turns a missing cost basis into 0.

### If you upgrade with an open feature
- The checker now asks for proofs in an Evidence Pack from an older version. Run `/agentic-pm:research <slug>` to add them, or finish the feature with the version that you started with.
- A GO from an older version needs an `Approved version` line. The checker shows the line to add.

## 3.0.0-alpha.3 (2026-12-23)

Company skills are simpler to set up.

### Changed
- `/agentic-pm:setup` proposes a list and asks one question.
- `product/team-context.md` has one short line for each step, such as `- qa: acme-qa:test-standards`. It was a table with five columns.
- The agents follow each skill that you list. If one is missing, the step stops and says so. There is no "required" column.

If you ran `/agentic-pm:setup` with 3.0.0-alpha.2, run it again.

## 3.0.0-alpha.2 (2026-12-23)

The agents can follow your company's own skills and plugins, and read your data.

### Added
- `/agentic-pm:setup`: lists the skills, plugins and connectors that you have, and saves which step uses each one. You decide which are required.
- Each agent loads the company skills for its step before it starts. If a required one is not there, it stops and says so.
- The handoff file and the PR description name each company skill that the agents followed. The checker reports a required skill that the last step did not use.
- `/agentic-pm:analytics` and `/agentic-pm:research` can read a connector, such as Datadog, Jira or Notion. They only read, and they save what they used as a file.
- Sample company skills in `sample-data/company-skills/`.

### Fixed
- The push block now covers the helpers that our agents start. A company skill with `context: fork` runs in a helper, and it could push.

### If you upgrade
- All earlier files stay valid. Without a table of company skills, nothing changes.

## 3.0.0-alpha.1 (2026-12-23)

First step to version 3. The plugin now builds the complete feature and gives engineers a finished branch. Engineers push it, review it and go live.

### Added
- `/agentic-pm:handoff`: packs the branch that QA verified, writes the PR text and the exact commands, and later records what the engineers said. MERGED closes the feature. CHANGES starts a new round with their comments.
- A block on push, pull request, merge, publish and deploy commands. It works for this plugin's agents only. A person can still run them.
- Feature switches: a new feature is off by default, and QA checks that nothing changes for users while it is off.
- Rounds: after HOLD, ANOTHER-ROUND or CHANGES, the work continues on the same branch, and the files of the last round stay as a record.
- `metrics-baseline.md`: `/agentic-pm:analytics` can read your numbers before research starts, or compare new numbers with the last cycle's targets.

### Changed
- **Gate B has a new question: do engineers get this build?** The answers are HAND-OFF, ANOTHER-ROUND, PIVOT and STOP. It comes before a release, not after.
- The development agent keeps its work on a local branch. It no longer opens a draft PR.
- The QA verdict is READY or HOLD. It was RELEASE or HOLD.
- `/agentic-pm:analytics` is optional, and it starts a cycle. It no longer prepares Gate B.
- The three README pictures and the diagrams show the new flow.

### If you upgrade with an open feature
- A feature that has a `gate-b-review.md` counts as closed. Start its next cycle with `/agentic-pm:analytics` or `/agentic-pm:research`.
- A feature that is in Development or QA: rename its `delivery-evidence.md` to `delivery-evidence-1.md` and run `/agentic-pm:develop` again. The agent continues on the same branch and writes the new file.
- All earlier files stay valid.

## 2.0.2 (2026-12-22)

A review of the whole plugin as a first-time user.

### Fixed
- After a Gate A REWORK, `/agentic-pm:start` sent you back to Gate A on the old slice. The REWORK now stays on record until the rework is done, and the next step is `/agentic-pm:spec` or `/agentic-pm:prototype`, as you chose.
- You could reach the next step without a chance to confirm the KPIs or the chosen option. The agents were told to ask you, but an agent cannot ask a person. `/agentic-pm:roadmap` and `/agentic-pm:prototype` now ask, and the next step waits for your answer.
- The install steps ended in an error, because the plugin is already enabled after the install.
- The sample-data steps used a folder that the install does not create.
- `kpi_window.py` failed on CSV files from Excel, and gave wrong numbers for dates such as 10/05/2026. It now reads `8.1%` and `$1,200`, and refuses dates that are not YYYY-MM-DD.
- The checker could not read the euro sign on Windows.

### Changed
- The slash menu shows the 12 commands. The 16 skills that agents load are no longer in it.
- Every command ends with one next step and offers to run it. `--stages` gives the exact command to run, and who acts.
- `/agentic-pm:help` shows the steps in order. The first run of `/agentic-pm:start` asks two questions, and you can skip both.
- `perspective-reviewer` can only read files.

### Added
- Check `REWORK_NO_TARGET`: a REWORK says whether the slice or the option goes back.

### If you have an open REWORK from 2.0.0 or 2.0.1
- Rename the newest `gate-a-decision-<n>.md` back to `gate-a-decision.md`, and add `- Rework: slice` or `- Rework: option` as the first line under Conditions.

## 2.0.1 (2026-12-22)

### Fixed
- The seven lane agents can now load skills. In 2.0.0 their tool lists left out the `Skill` tool, so no agent could load a skill, not even `operating-rules`. The skills an agent always needs are now in its context from the start. It loads the others when it needs them.
- research-agent now uses `win-loss-analysis` and `codebase-discovery` when a source calls for them. Before, no agent named `win-loss-analysis`.

### Added
- A rule that agents never run an `/agentic-pm:` command. Only a person starts one.
- Evals that fail if an agent cannot reach a skill it names, and `evals/run_skill_evals.py`, which checks this in the real Claude Code without a sign-in.

## 2.0.0 (2026-12-22)

First stable release. The repository is now Agentic-PM only.

### Removed
- The 1.x plugin and its sample data (`sample-data/brainstorm`, `sample-data/codebase`). Its last commit on `main` is `a0f66af34d904ca8ac4593c1fe50b5de6ea03e70`, if you need to recover it.

### Changed
- The marketplace is now named `agentic-pm`. Install with `claude plugin install agentic-pm@agentic-pm`.
- The 2.0.0-alpha entries below are the phases that built this release.

### Upgrading from 1.x
- Remove the old marketplace with `claude plugin marketplace remove <old name>` (run `claude plugin marketplace list` to see it), then follow the install steps in the README.
- Projects keep their files. 1.x project files are not read by Agentic-PM; start a feature with `/agentic-pm:start`.

## 2.0.0-alpha.5 (unreleased)

Phase 5: measure the outcome and close the loop. All seven agents and both gates are now in.

### Added
- `analytics-agent` (prepares Gate B): after a person released the feature, measures every KPI and guardrail against real data and writes `gate-b-review.md` as PENDING, with learnings and new sources for the next cycle.
- Commands `/agentic-pm:analytics` and `/agentic-pm:gate-b`. Gate B records only the person's explicit answer; CONTINUE or PIVOT creates the next cycle folder, STOP moves the learnings to "Sources waiting for research".
- `scripts/kpi_window.py`: before/after numbers from a metrics CSV (mean of 4 periods before release, latest or mean after).
- Gate B review has a Measurement section (release date, data, method). Met and Held may be `unknown` when there is no data yet.
- New checks: `MET_MISMATCH` and `HELD_MISMATCH` (yes/no must agree with the numbers and the target's direction), `BAD_MET`, `NO_NEW_SOURCES` on CONTINUE or PIVOT, `GATE_B_BEFORE_RELEASE`. Agent checks for analytics (actuals match the data, Gate B left PENDING, release date, new sources) and a live `analytics` case.

### Changed
- A RELEASE stays at stage `verified` until `Merged by` names a person; then the feature is `measuring`.

## 2.0.0-alpha.4 (unreleased)

Phase 4: the Engineer lane, from Gate A GO to a release verdict.

### Added
- `development-agent` (prepares Merge): builds the slice on a branch with one test per acceptance criterion, opens a draft PR, and writes `delivery-evidence.md` with `Verdict: PENDING`. Never merges or deploys. Works without a repository too, under the feature's `build/` folder.
- `qa-agent` (prepares Release): reruns the tests itself, verifies every criterion, NFR and guardrail, and gives RELEASE or HOLD. Never changes code.
- Commands `/agentic-pm:develop` and `/agentic-pm:qa`. Skill `acceptance-tests` (criterion to test to evidence row).
- `sample-data/intake-app`: a tiny runnable Python app to try the Engineer lane on, plus a reference build in `evals/expected/transition-intake/engineer/`.
- New checks: `NO_BRANCH`, `MERGED_BY_AGENT`, `MERGED_BEFORE_RELEASE`, `BAD_RESULT`, `RESULT_NOT_VERIFIED`. Agent checks for development (evidence left pending, cited tests exist and pass, default branch untouched) and QA (a verdict, no code changed, nothing merged). Live cases `develop`, `qa` and `qa-hold` (a buggy build QA must hold).

### Changed
- Delivery evidence has a `PENDING` verdict and `pending` results while QA has not verified. A RELEASE moves the feature to stage `verified`; it reaches `measuring` once a person releases.
- A HOLD archives the evidence as `delivery-evidence-<n>.md` before the fix.

## 2.0.0-alpha.3 (unreleased)

Phase 3: from picked feature to an approved slice.

### Added
- `prototype-agent` (decides Option): builds a throwaway prototype per option under `prototypes/`, scores the options and records `Chosen: O-n`.
- `spec-design-agent` (decides Spec + design): writes the Product Slice and prepares Gate A as PENDING.
- `perspective-reviewer`: optional Gate A pre-read from five perspectives, run in parallel.
- Commands `/agentic-pm:prototype`, `/agentic-pm:spec` and `/agentic-pm:gate-a`. Gate A records only the person's explicit answer and archives the file on REWORK.
- Skills ported from 1.x and made domain-neutral: `requirements-generator`, `nfr-definition`, `canonical-data`, `api-contracts`, `event-integration`, `migration-path`, `operating-model`. New `design-decisions` skill (tradeoffs and decision records).
- Agent checks and reference outputs for the prototype and spec agents. Live-run cases for both.


## 2.0.0-alpha.2 (unreleased)

Phase 2: the Product Lead lane's first two agents.

### Added
- `research-agent` (decides Sources, writes the Evidence Pack) with workers `theme-extractor` and `evidence-gap-check`.
- `roadmap-agent` (decides Priorities, writes the Outcome Contract) using the scoring skill.
- Commands `/agentic-pm:research` and `/agentic-pm:roadmap`.
- Skills ported from 1.x and made domain-neutral: `research-synthesis`, `market-sizing`, `win-loss-analysis`, `codebase-discovery`.
- `check_handoffs.py --stages`: derives each feature's stage, closed flag and next step from the files. `start` and `status` use it and skip closed features.
- New checks: failed tests with RELEASE, acceptance criteria without results, story headings without an S-n ID, findings with unknown or no sources, confidence above 0.25 without evidence, feature slug mismatch, duplicate decision lines.
- Agent evals: `evals/agent_checks.py`, reference outputs for `sample-data/research` in `evals/expected/`, and a live runner `evals/run_agent_evals.py` (needs a signed-in `claude`, not in CI).

### Changed
- Gate signer check flags names ending in `-agent` or exactly "Claude", so a person named Claude can sign.
- Story IDs are read as `S-n` even with a colon after them.
- On Gate A REWORK, the old gate file is archived as `gate-a-decision-<n>.md`, never deleted.


## 2.0.0-alpha.1 (unreleased)

First preview of Agentic-PM, a rewrite of the 1.x plugin.

### Added
- Plugin `agentic-pm` with commands `start`, `status`, `help`.
- `operating-rules` skill: lanes, chain, gate order and the hard rules (never sign a gate, never merge, never deploy). Every command loads it first.
- 7 handoff templates, in chain order: Evidence Pack, Outcome Contract, Option Assessment, Product Slice, Gate A decision, Delivery evidence, Gate B review.
- Gate A approves the finished Product Slice before any code. Gate B reviews the outcome after a RELEASE. Agents may leave gates `PENDING`. Only a person decides.
- `start` routes for every state, including NO-GO, REWORK, HOLD, STOP and a next cycle after Gate B.
- Skills: `handoff-artifacts`, `prioritization-scoring` (cost / time to market / value; team bands read from `product/team-context.md` first).
- Domain-neutral team context template and generic checklists.
- `scripts/check_handoffs.py`: checks structure, traceability, bands and score math, option choice, gate order and signatures, and QA verdicts.
- Eval harness (`evals/`): golden fixture, sample metrics check, 5 valid-state cases and 35 break cases, run in CI.
- Sample metrics data (`sample-data/metrics/`).
- Mermaid diagrams in `diagrams/`.

### Not yet included
- The 7 agents. They arrive in phases 2 to 5.
