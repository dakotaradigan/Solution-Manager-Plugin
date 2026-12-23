# Agentic-PM

Agents handle the research and the backlog. Your team decides what to build.

Agentic-PM is a Claude Code plugin for agentic product management in any domain. Seven agents work in three lanes. Each lane belongs to the person who decides: Product Lead, Architect, Engineer. Agents hand work to each other through files. Two human gates control what gets built (Gate A, on the finished Product Slice) and what continues (Gate B, on the measured outcome). Agents never sign a gate, merge or deploy.

> **Version 2.0.2.** All seven agents and both gates, with handoff templates, scoring and the checker. See the [changelog](CHANGELOG.md).

## How it works

```mermaid
flowchart LR
    R["Research agent"] -- "Evidence Pack" --> RM["Roadmap agent"]
    RM -- "Outcome Contract" --> P["Prototype agent"]
    P -- "Option Assessment" --> S["Spec & design agent"]
    S -- "Product Slice" --> GA{{"Gate A"}}
    GA -- "GO" --> D["Development agent"]
    D -- "Code, tests, draft PR" --> Q["QA agent"]
    Q -- "Delivery evidence" --> A["Analytics agent"]
    A --> GB{{"Gate B"}}
    GB -. "metrics become the next source" .-> R
```

More diagrams: [diagrams/README.md](../../diagrams/README.md).

## Commands

| Command | What it does |
|---------|--------------|
| `/agentic-pm:start` | Start here. Finds the next step for each feature. |
| `/agentic-pm:status` | Funnel view plus a check of every handoff file. |
| `/agentic-pm:research` | Product Lead: build a feature's Evidence Pack from your inputs. |
| `/agentic-pm:roadmap` | Product Lead: KPIs, a scored backlog and the Outcome Contract. |
| `/agentic-pm:prototype` | Product Lead: prototype and score options, record the chosen one. |
| `/agentic-pm:spec` | Architect: write the Product Slice and prepare Gate A. |
| `/agentic-pm:gate-a` | Product Lead: decide GO, NO-GO or REWORK on the slice. |
| `/agentic-pm:develop` | Engineer: build the slice on a branch with tests, open a draft PR. |
| `/agentic-pm:qa` | Engineer: verify every acceptance criterion, give RELEASE or HOLD. |
| `/agentic-pm:analytics` | Product Lead: after release, measure every KPI and guardrail and prepare Gate B. |
| `/agentic-pm:gate-b` | Product Lead: decide CONTINUE, PIVOT or STOP; start the next cycle. |
| `/agentic-pm:help` | Lanes, agents, gates and commands. |

## Install

In your terminal:

```bash
claude plugin marketplace add https://github.com/dakotaradigan/Agentic-PM
claude plugin install agentic-pm@agentic-pm
```

Then start Claude Code in your project folder. If it is already open, run `/reload-plugins`. The handoff checker needs Python 3.9 or later.

## Set up for your team

Run `/agentic-pm:start`. On the first run it creates `product/` in your project and asks for the lane owners and your main KPIs. You can skip both. Add the rest to `product/team-context.md` when you need it: your repositories and test command before `/agentic-pm:develop`, and your own scoring bands if the defaults do not fit.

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
```

To try the analytics agent and Gate B, use the released sample feature and its metrics:

```bash
mkdir -p product/features metrics
cp -r ../Agentic-PM/evals/fixtures/onboarding-checklist product/features/ && rm product/features/onboarding-checklist/gate-b-review.md
cp ../Agentic-PM/sample-data/metrics/trial-funnel.csv metrics/
# in Claude Code:
/agentic-pm:analytics onboarding-checklist metrics/trial-funnel.csv
/agentic-pm:gate-b onboarding-checklist
```

## Safety: agents never merge or deploy

development-agent and qa-agent are told never to merge, approve, push to the default branch or deploy, and the checker flags a merge by an agent or before RELEASE. Claude Code ignores hooks and permission modes in plugin agents, so to enforce it, add deny rules to your project's `.claude/settings.json`:

```json
{
  "permissions": {
    "deny": ["Bash(gh pr merge *)", "Bash(gh pr ready *)", "Bash(git push --force *)", "Bash(git push origin main)", "Bash(git push origin main *)"]
  }
}
```

## Check your handoffs

Run `/agentic-pm:status`. It checks every handoff file and says which command fixes each problem.

To run the checker in your own scripts or CI, use a clone of this repository:

```bash
python3 <clone>/plugins/agentic-pm/scripts/check_handoffs.py product/features/<feature-slug>
```
