# Team context

Fill this in for your team. Every agent reads it. All sections are optional, but outputs get sharper the more you fill in.

## Product and domain

- Product: [what you build, for whom]
- Domain terms agents should use: [glossary]
- Rules or regulations that apply: [list, or "none"]

## People in each lane

| Lane | Person or role | Decides |
|------|----------------|---------|
| Product Lead | [name] | Sources, Priorities, Option, Gate A, Gate B |
| Architect | [name] | Spec and design |
| Engineer | [name] | Push, merge and go-live |

## North-star KPIs

| Metric | Current | Where measured |
|--------|---------|----------------|
| [metric] | [value] | [dashboard, query] |

## Scoring bands

Leave empty to use the defaults in the `prioritization-scoring` skill (€ and weeks).

| Band | Cost | Time to market |
|------|------|----------------|
| 1 | | |
| 2 | | |
| 3 | | |
| 4 | | |
| 5 | | |

## Systems and code

- Repositories: [links]
- Default branch: [for example `main`]
- Test command: [for example `npm test`]
- Feature switches: [how your team turns a feature on, for example LaunchDarkly or an environment variable]
- Branch and PR rules: [for example "feature branches, squash merge"]

## Company skills and connectors

Your own skills, other plugins and data connectors that Agentic-PM uses. `/agentic-pm:setup` fills this in. With no rows, the agents use only their own skills.

- Step: `analytics`, `research`, `roadmap`, `prototype`, `spec`, `develop` or `qa`.
- Type: `skill` (an agent follows it) or `connector` (`analytics` and `research` only read from it).
- Required: `yes` stops the step when the skill or connector is not there.

| Step | Name | Type | Required | Use it for |
|------|------|------|----------|------------|
