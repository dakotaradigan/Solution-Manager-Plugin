# Agentic-PM

Agents research, build and test. Your team decides. Engineers push and go live.

Agentic-PM is a Claude Code plugin for agentic product management in any domain. Seven agents work in three lanes. Each lane belongs to the person who decides: Product Lead, Architect, Engineer. Agents hand work to each other through files. Two human gates control what gets built (Gate A, on the finished Product Slice) and what engineers get (Gate B, on the finished build). Agents never sign a gate, and never push, merge or deploy.

> **Version 3.0.0-alpha.2.** The plugin ends in a finished branch for engineers, and its agents can follow your company's own skills. A test set and production checks come later. See the [changelog](CHANGELOG.md).

## How it works

```mermaid
flowchart LR
    R["Research agent"] -- "Evidence Pack" --> RM["Roadmap agent"]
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
| `/agentic-pm:setup` | Choose which company skills, plugins and data connectors the agents use. |
| `/agentic-pm:status` | Funnel view plus a check of every handoff file. |
| `/agentic-pm:research` | Product Lead: build a feature's Evidence Pack from your inputs. |
| `/agentic-pm:roadmap` | Product Lead: KPIs, a scored backlog and the Outcome Contract. |
| `/agentic-pm:prototype` | Product Lead: prototype and score options, record the chosen one. |
| `/agentic-pm:spec` | Architect: write the Product Slice and prepare Gate A. |
| `/agentic-pm:gate-a` | Product Lead: decide GO, NO-GO or REWORK on the slice. |
| `/agentic-pm:develop` | Engineer: build the slice on a local branch, behind a switch, with tests. |
| `/agentic-pm:qa` | Engineer: verify every acceptance criterion, give READY or HOLD. |
| `/agentic-pm:gate-b` | Product Lead: decide HAND-OFF, ANOTHER-ROUND, PIVOT or STOP on the finished build. |
| `/agentic-pm:handoff` | Engineer: pack the branch, write the PR text, and later record what the engineers said. |
| `/agentic-pm:analytics` | Product Lead: read your numbers before research, or after engineers went live. Optional. |
| `/agentic-pm:help` | Lanes, agents, gates and commands. |

## Install

In your terminal:

```bash
claude plugin marketplace add https://github.com/dakotaradigan/Agentic-PM
claude plugin install agentic-pm@agentic-pm
```

Then start Claude Code in your project folder. If it is already open, run `/reload-plugins`. The handoff checker needs Python 3.9 or later.

## Set up for your team

Run `/agentic-pm:start`. On the first run it creates `product/` in your project and asks for the lane owners and your main KPIs. You can skip both. Add the rest to `product/team-context.md` when you need it: your repositories, test command and feature switches before `/agentic-pm:develop`, and your own scoring bands if the defaults do not fit.

## Use your company's skills, plugins and data

Run `/agentic-pm:setup`. It lists the skills, plugins and connectors that you have, proposes which step can use each one, and saves your choice in `product/team-context.md`:

| Step | Name | Type | Required | Use it for |
|------|------|------|----------|------------|
| develop | `acme-code-style` | skill | yes | Code style |
| qa | `acme-qa:test-standards` | skill | yes | Test rules |
| analytics | `datadog` | connector | no | Product metrics |

- **Skills.** The agent for that step loads them before it starts. The handoff file and the PR description name each one. If a required skill is not there, the step stops and says so.
- **Who wins when rules differ.** Your skills decide code style, tools and tests. Agentic-PM decides the gates, the evidence and the "never push" rule. The push block also covers a skill that runs in its own helper.
- **Connectors.** `/agentic-pm:analytics` and `/agentic-pm:research` read from them, for example Datadog, Jira or Notion. They only read, and they save what they used as a file in the feature folder. Use an account that can only read. For Datadog, that is a [role without `mcp_write`](https://docs.datadoghq.com/mcp_server/setup/). No connector? Give a CSV export.
- **Limits.** An agent cannot load a skill that only a person can start (`disable-model-invocation: true`). Skills in another repository load after `/add-dir <repository>`.

To try it, copy the sample skill before `/agentic-pm:setup`: `mkdir -p .claude/skills && cp -r ../Agentic-PM/sample-data/company-skills/acme-code-style .claude/skills/`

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

## Safety: agents never push, merge or deploy

- **A block, not only a rule.** The plugin has a [hook](https://code.claude.com/docs/en/hooks) that checks each shell command of its agents. It stops the usual push, pull request, merge, publish and deploy commands. It also covers a helper that one of them starts. It does not change what you, Claude in your main session or other plugins can do.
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
