---
artifact: product-slice
feature: onboarding-checklist
written_by: spec-design-agent
lane: architect
upstream: [option-assessment.md, outcome-contract.md]
status: handed-off
---

# Product Slice: Onboarding checklist

## Epic

New trial users see a 4-step checklist in a side panel. It leads them to invite a teammate early, which moves KPI-2 and KPI-1.

## Stories

### S-1 Show the checklist to new trials

As a new trial user, I want a short list of first steps, so that I know what to do first.

- Traces to: KPI-2
- Evidence: E-2
- Acceptance criteria:
  - [ ] Given a new trial in the test group, when the user first logs in, then the side panel shows 4 steps.
  - [ ] Given all 4 steps are done, when the user reloads, then the panel is hidden.

### S-2 Invite a teammate from the checklist

As a new trial user, I want to invite a teammate from the checklist, so that my team can try the app with me.

- Traces to: KPI-1, KPI-2
- Evidence: E-1
- Acceptance criteria:
  - [ ] Given the checklist is open, when the user enters an email and sends, then an invite is sent, the step is marked done and `onboarding.step_completed` is recorded.

## Design

- Data: `onboarding_progress` (user_id, step_id, completed_at).
- Interface: reuse the Accounts invite API, `POST /invites`.
- Events: `onboarding.step_completed` with the step name, sent once for each step.

## Measurement

| ID | Event or field | Recorded when | New or existing |
|----|----------------|---------------|-----------------|
| KPI-1 | `subscription.started` | A trial becomes a paid account | existing |
| KPI-2 | `onboarding.step_completed` with step `invite` | A user sends the first invite from the checklist or the team page | new |
| G-1 | Tickets with the tag `day-1` in the support tool | Support opens a ticket for a trial on its first day | existing |

## Privacy and security

- Personal data: the email address of the invited teammate. The Accounts API stores it, and the event does not hold it.
- Who can see it: the owner of the trial and support.
- Kept for: 30 days when nobody accepts the invite, as the Accounts API does today.

## Rollout

- First: 50% of new trials for 6 weeks.
- Then: all new trials, when KPI-2 is above 38% in the first group and G-1 holds.
- Stop: the Product Lead turns the switch off when G-1 goes above 4.
- Judge after: 6 weeks. 8% to 11% needs about 1,180 trials in each group, and each group gets about 205 a week.

## Cost

- Estimate: one engineer and one designer for 4 days, about €6k. It adds no monthly cost. Cost 2, time to market 1.
- Confirmed by: Engineer (sample), 2026-11-20

## NFRs

Format: Quality + Target + Conditions + Measurement.

- Latency: panel renders in under 200 ms at p95 under normal load, measured by front-end timing.

## Test set

n/a: each step of the checklist is done or not, so the acceptance tests are enough.

## Out of scope

- Checklist for existing paid users.

## Handoff

- Next step: Gate A. The Product Lead approves this slice before any code.
- After GO: development-agent builds it.
