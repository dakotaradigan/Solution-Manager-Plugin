# Agentic-PM

Agents research, build and test. Your team decides. Engineers push and go live.

Agentic-PM is a Claude Code plugin for agentic product management in any domain. Seven agents work in three lanes. Each lane belongs to the person who decides: Product Lead, Architect, Engineer. Agents hand work to each other through files. Two human gates control what gets built (Gate A, on the finished Product Slice) and what engineers get (Gate B, on the finished build). Agents never sign a gate, and never push, merge or deploy.

> **Version 3.0.0-beta.1.** The plugin ends in a finished branch for engineers and later asks if the KPIs moved. Its agents can follow your company's own skills, and it refuses product work without proof. It tests a build on many cases, improves it in rounds, and checks it for production. See the [changelog](CHANGELOG.md).

## How it works

```mermaid
flowchart LR
    R["Research agent"] -- "Evidence Pack" --> RM["Roadmap agent"]
    SP(["Ready spec or small change"]) -. "short path" .-> S
    RM -- "Outcome Contract" --> P["Prototype agent"]
    P -- "Option Assessment" --> S["Spec & design agent"]
    S -- "Product Slice" --> GA{{"Gate A"}}
    GA -- "GO" --> D["Development agent"]
    D -- "Local branch" --> Q["QA agent"]
    Q -- "Delivery evidence" --> GB{{"Gate B"}}
    GB -- "ANOTHER-ROUND" --> D
    GB -- "HAND-OFF" --> ENG(["Engineers push, review, go live"])
    ENG -- "New metrics" --> A["Analytics agent"]
    A -. "Metrics baseline" .-> R
```

More diagrams: [diagrams/README.md](../../diagrams/README.md).

## Commands

| Command | What it does |
|---------|--------------|
| `/agentic-pm:start` | Start here. Finds the next step for each feature. |
| `/agentic-pm:setup` | Let the agents use your company's own skills and data. |
| `/agentic-pm:status` | Funnel view plus a check of every handoff file. With a feature: one page about it, to share. |
| `/agentic-pm:research` | Product Lead: build a feature's Evidence Pack from your files and the web. |
| `/agentic-pm:roadmap` | Product Lead: KPIs, a scored backlog and the Outcome Contract. Without a feature: now, next and later for all of them. |
| `/agentic-pm:prototype` | Product Lead: prototype and score options, record the chosen one. |
| `/agentic-pm:spec` | Architect: write the Product Slice, ready for Gate A. Also starts from a ready spec or a small change. |
| `/agentic-pm:gate-a` | Product Lead: decide GO, NO-GO or REWORK on the slice. |
| `/agentic-pm:develop` | Engineer: build the slice on a local branch, behind a switch, with tests. Then improve it in rounds against a test set. |
| `/agentic-pm:qa` | Engineer: verify every acceptance criterion, do the production checks, give READY or HOLD. |
| `/agentic-pm:gate-b` | Product Lead: decide HAND-OFF, ANOTHER-ROUND, PIVOT or STOP on the finished build. |
| `/agentic-pm:handoff` | Engineer: pack the branch, write the PR text, and later record what the engineers said and when users got it. |
| `/agentic-pm:analytics` | Product Lead: read your numbers before research (optional), or see if the KPIs moved after the go-live. |
| `/agentic-pm:help` | Lanes, agents, gates and commands. |

## Install

In your terminal:

```bash
claude plugin marketplace add https://github.com/dakotaradigan/Agentic-PM
claude plugin install agentic-pm@agentic-pm
```

Then start Claude Code in your project folder. If it is already open, run `/reload-plugins`. The handoff checker needs Python 3.9 or later.

## Set up for your team

Run `/agentic-pm:start`. On the first run it creates `product/` in your project and asks for your company and product, the lane owners and your main KPIs. You can skip any of them. Add the rest to `product/team-context.md` when you need it: your repositories, test command and feature switches before `/agentic-pm:develop`, and your own scoring bands if the defaults do not fit.

## What research can read

Put your files in `research/`, or give links to `/agentic-pm:research`.

- **Files.** Text, CSV, Word, PowerPoint, Excel and PDF. PDF needs [poppler](https://poppler.freedesktop.org) (`brew install poppler`) or `pip install pypdf`. Claude reads a picture or a scan itself.
- **Competitors, from the web.** You choose the web for each research run. The agent first learns your company from its website: what you sell, what you work with, and who you compete with. You confirm that once, and `product/team-context.md` keeps it for every feature. Then it looks at how up to five competitors solve this one problem, with a quote for each fact.
- **What leaves your company.** Search words hold public names only: your company, its products and its competitors. The agents are told never to search for a client, a person, an internal number or a plan that is not public.
- **Copies.** The text of a PDF, an Office file or a web page is saved in the feature's `sources/` folder. The checker looks up each quote there. Do not commit that folder if the originals must stay private.
- **Nothing is skipped in silence.** If a file cannot be read, such as a recording, the result names it and says why.

When only people can close a gap, you get help with that too. Research writes an interview guide, and the prototype step writes a plan for a user test with a pass mark. You do the talks and add the notes.

## Short path: a small change, or a spec that is ready

Not all work needs research, a scored backlog and three options. Start at the spec:

```
/agentic-pm:spec invite-reminder Send one reminder when nobody accepted an invite after 2 days
/agentic-pm:spec new-export docs/export-spec.docx
```

You say why it can skip these steps, what should get better, and what must not get worse. The spec quotes your words or your document for each need, and lists what it had to assume. From there all is the same: Gate A, the build, QA and Gate B. Gate A says first that nobody did research, and who decided that.

An example: [`evals/expected/invite-reminder/`](../../evals/expected/invite-reminder/product-slice.md).

## One page to share

Run `/agentic-pm:status <feature>`. It writes one page for people who do not know the plugin, such as your manager or the sales team: what users get, why, the expected result, the cost, who decided what, and what nobody knows yet. The checker refuses a number that is not in the feature's files, so the page cannot promise more than the spec does. Copy it to your own tool.

An example: [`evals/expected/summary.md`](../../evals/expected/summary.md).

## Where your judgment counts

The scores give an order. They do not decide. You do, at these points:

- **The KPIs, the reach and the change.** `/agentic-pm:roadmap` says in plain words what the pick stands on, and asks if it fits what you know. Your own number needs no finding. The file marks it "Product Lead", so nobody takes it for data.
- **Another pick.** Choose an item with a lower score when you have a reason that no score has, such as compliance or strategy. The file keeps your reason, your name and the date.
- **The cost.** The spec estimates it again and asks for a person who knows the code. Gate A shows the cost, and says so if nobody confirmed it.
- **The result.** A merge does not close a feature. When the KPIs can answer, `/agentic-pm:start` asks if they moved. Then you say if the work is done or goes on.

## One roadmap for all features

Run `/agentic-pm:roadmap` without a feature. It puts your open features, and the backlog ideas that nobody started, in one table: now, next, later and not doing. Each row says what the KPI should do, such as "9 to about 6.5 days (target 6)".

- **The score gives the first order.** How many features fit in Now is your number: "Features at the same time" in `product/team-context.md`.
- **You have the last word.** Say what to move and why. The roadmap keeps your reason, also when the scores change.
- **It stays current.** The table is made from the features' own files, so nobody has to maintain it. A shipped feature stays in it until someone checked its KPIs.

An example: [`evals/expected/roadmap.md`](../../evals/expected/roadmap.md).

## A test set, and rounds that make the build better

Some outputs are not simply right or wrong: AI answers, matches, or files from outside. For these, the spec sets a target, such as "90% of the cases". `/agentic-pm:develop` then does four things:

1. **Write the cases.** The QA agent writes 20 to 50 cases from your research, and made-up ones for what the research does not cover. You add cases from your own work.
2. **Hold some back.** One case in three is hidden from the agent that builds. A change that only fits the known cases shows up there.
3. **Improve in rounds.** Each round makes one change, runs all cases again, and keeps the change only if it helps. Else it is undone. It stops at the target, or after three rounds.
4. **Let a person read.** When no script can say if an output is good, you read outputs on a simple page and press P or F. Your mark wins over the agent's.

The log of the sample feature, with one bad change that was undone:

| Round | Change | Known cases | Held-back cases | Decision |
|-------|--------|-------------|-----------------|----------|
| 0 | First version | 20 of 28 | 9 of 13 | Baseline |
| 1 | Find the header below other lines | 23 of 28 | 11 of 13 | Keep |
| 2 | Leave out symbols that we do not know | 23 of 28 | 10 of 13 | Undo: a case that must always pass fails |
| 3 | Leave out the lines with a total | 26 of 28 | 13 of 13 | Keep |

Gate B shows the scores and what still fails. Engineers get the test set with the branch. All files: [`evals/expected/transition-intake/engineer/test-set/`](../../evals/expected/transition-intake/engineer/test-set/rounds.md).

**Tools that you already use.** None is needed, and the agents know how to use these:

- [Promptfoo](https://www.promptfoo.dev) compares outputs side by side. One command writes its config from your cases.
- [HALO](https://github.com/context-labs/halo) reads the traces of an AI agent and says what fails often. It sends them to a model provider, so use made-up cases only.
- [evals-skills](https://github.com/ai-evals-course/evals-skills) goes deeper into error analysis and AI judges. Add it with `/agentic-pm:setup`.
- Datadog and other monitoring tools show failures after the go-live. Each one becomes a new case.

## Production checks

Engineers should only have to review and push. So `/agentic-pm:qa` does 18 checks before they see the build, and gives a score:

```
14 of 16 checks pass (87%)
  open  SEC-3  Each new way in checks who is allowed: test it when the endpoints exist (Engineer)
  open  OPS-3  An alert says when the stop number is reached: the sample has no monitoring tool (Engineer)
```

| Area | What it checks |
|------|----------------|
| Function | Every acceptance criterion and the full test suite |
| AI quality | The target of the test set, and the cases that must always pass |
| Security | Keys in the code, new packages, access, bad input, personal data |
| Load | The expected volume, with made-up data |
| Operations | Errors that someone can see, the KPI records, an alert |
| Data | Data changes, forward and back |
| Release | Off by default, the undo steps, nothing left over |

- **Open is not hidden.** A check that nobody could run is open, never passed. Each open check has a reason and a person who takes it. An open check that an agent can fix is a HOLD.
- **A script does what a script can do.** It looks for keys and debug output in the new code, and it looks up each test that the agent names as a proof.
- **Engineers get a go-live guide** in the PR text: what must be ready, how to turn it on, what to watch, how to undo it, and what to do when something fails.
- **More checks?** Add your security review skill to `qa` with `/agentic-pm:setup`. Its checks count in the score too.

100% means that every check we can do before production passes. It is not a promise: made-up data is not real use. An example: [`production-checks.md`](../../evals/expected/transition-intake/engineer/production-checks.md).

## Use your company's skills and data

Run `/agentic-pm:setup`. It finds the Claude skills, plugins and data connectors that you have, and proposes where the agents can use them. Say yes, and it saves a short list in `product/team-context.md`:

```
- develop: acme-code-style
- qa: acme-qa:test-standards
- Read from: Datadog for metrics, Jira for tickets
```

- **Skills.** The agents follow what you list, and the PR text names it. If a skill is missing, the step stops and says so. Your skills decide code style, tools and tests. The gates and the "never push" rule stay.
- **Data.** Connectors are only read, so use an account that [can only read](https://docs.datadoghq.com/mcp_server/setup/). A CSV export works too.

## Try it on sample data

The sample data is in the repository, not in the installed plugin. Get a copy and make a test project beside it:

```bash
git clone https://github.com/dakotaradigan/Agentic-PM
mkdir try-agentic-pm && cd try-agentic-pm
cp -r ../Agentic-PM/sample-data/research research
claude
```

In Claude Code, start with research on the sample notes. Then say yes to each next step, up to Gate A:

```
/agentic-pm:research transition-intake research/
```

Compare your output with `evals/expected/transition-intake/` in the repository.

To try the Engineer lane after a GO, copy the sample app in as a git repository and name it in `product/team-context.md` under "Systems and code":

```bash
cp -r ../Agentic-PM/sample-data/intake-app app && (cd app && git init -q -b main && git add -A && git commit -qm "Sample app")
# in Claude Code:
/agentic-pm:develop transition-intake
/agentic-pm:qa transition-intake
/agentic-pm:gate-b transition-intake
/agentic-pm:handoff transition-intake
```

To try the analytics agent, use a sample feature that engineers took live, and its metrics. This starts the next cycle:

```bash
mkdir -p product/features metrics
cp -r ../Agentic-PM/evals/fixtures/onboarding-checklist product/features/
cp ../Agentic-PM/sample-data/metrics/trial-funnel.csv metrics/
# in Claude Code:
/agentic-pm:analytics onboarding-checklist-2 metrics/trial-funnel.csv
```

## What the checker refuses

An agent can write a page that looks complete and says nothing. So a script checks the content too:

- **No proof, no finding.** Each finding has the exact words or a computed number from its source. The script looks each one up again. Every input is a source, or the pack says why not.
- **Numbers, not wishes.** A KPI has a baseline, a target and a date. A score says who an item reaches, from which finding, and how far it moves the KPI. It is never more certain than its evidence. When two scores are close, the file has to say so. A person can pick against the score, with a reason and a name.
- **Something to try, something to test.** Each option has a prototype, and notes from a user test or a plan for one. Each criterion says "Given, when, then".
- **Ready for the go-live.** The spec says which event records each KPI and guardrail, what happens to personal data, who gets the feature first, and which number stops it. It also has a cost, the same one that the score uses.
- **No result from one good week.** A target is met or missed only when the whole range of the number is on one side of it. Else the answer is "too early".
- **No READY below the target.** If the spec asks for a test set, the score must reach the target, on the commit that QA checked. A case that must always pass cannot fail. If an agent judged the outputs, a person read some of them too.
- **No pass without a proof.** A production check names the test, or the command and what it showed. "Looks good" is refused, and so is a score that the table does not have.
- **A GO is for one version.** If the contract, the option or the slice changes after a GO, Gate A opens again.

A script cannot say if an idea is good. Before Gate A, a reviewer agent checks each claim and shows you the ones that do not hold. Then you decide.

## Safety: agents never push, merge, deploy or decide a gate

- **A block, not only a rule.** The plugin has a [hook](https://code.claude.com/docs/en/hooks) that checks each shell command and file change of its agents. It stops the usual push, pull request, merge, publish and deploy commands, and a change to a gate file. It also covers a helper that one of them starts. And it keeps the held-back test cases away from the agent that builds. It does not change what you, Claude in your main session or other plugins can do.
- **No key leaves with the branch.** `/agentic-pm:handoff` looks for passwords and keys in the new code, and refuses to pack a branch that has one. It knows the common kinds. Your company's scanner knows more.
- **It cannot know every script.** Do not give the agents production passwords or keys.
- **Nothing is live after a merge.** The feature switch is off by default.
- **Test a command:** `python3 <clone>/plugins/agentic-pm/scripts/block_push.py --test "git push origin main"`

To stop a push from your main session too, add deny rules to your project's `.claude/settings.json`:

```json
{
  "permissions": {
    "deny": ["Bash(git push *)", "Bash(gh pr create *)", "Bash(gh pr merge *)"]
  }
}
```

## Check your handoffs

Run `/agentic-pm:status`. It checks every handoff file and says which command fixes each problem.

To run the checker in your own scripts or CI, use a clone of this repository:

```bash
python3 <clone>/plugins/agentic-pm/scripts/check_handoffs.py product/features/<feature-slug>
```
