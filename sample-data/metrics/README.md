# Sample metrics

`trial-funnel.csv` is weekly product data for a fictional team planner app. It goes with the golden eval feature in `evals/fixtures/onboarding-checklist/`.

| Column | Meaning | KPI in the fixture |
|--------|---------|--------------------|
| `trial_to_paid_pct` | Share of trials that convert to paid | KPI-1 |
| `invite_by_day3_pct` | Share of trials that invite a teammate by day 3 | KPI-2 |
| `day1_tickets_per_100` | Day-1 support tickets per 100 trials | G-1 (guardrail) |
| `checklist_live` | `yes` from the week the onboarding checklist shipped | — |

Use it to try `/agentic-pm:analytics`: the checklist went live on 2026-12-14. `plugins/agentic-pm/scripts/kpi_window.py` compares the weeks before and after, with a range. Write `trial_to_paid_pct/trials_started`, so that it knows the count behind each percentage. The eval suite checks that the baseline of the next cycle (`evals/fixtures/onboarding-checklist-2/`) matches.
