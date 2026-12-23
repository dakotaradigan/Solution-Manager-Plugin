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
  - [ ] Given the checklist is open, when the user enters an email and sends, then an invite is sent and the step is marked done.

## Design

- Data: `onboarding_progress` (user_id, step_id, completed_at).
- Interface: reuse the Accounts invite API, `POST /invites`.
- Events: `onboarding.step_completed` with the step name records KPI-2. The existing `subscription.started` billing event records KPI-1.

## NFRs

Format: Quality + Target + Conditions + Measurement.

- Latency: panel renders in under 200 ms at p95 under normal load, measured by front-end timing.

## Out of scope

- Checklist for existing paid users.

## Handoff

- Next step: Gate A. The Product Lead approves this slice before any code.
- After GO: development-agent builds it.
