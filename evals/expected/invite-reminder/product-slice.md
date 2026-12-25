---
artifact: product-slice
feature: invite-reminder
written_by: spec-design-agent
lane: architect
upstream: []
company_skills: []
status: handed-off
---

# Product Slice: Reminder for open invites

## Short path

Product Lead's call: five customers asked for it, and there is only one way to build it (Product Lead, sample, 2027-01-12)

- **E-1** One reminder goes out when an invite is still open after 2 days.
  - Proof: `sources/request.md` "Send one reminder email when nobody accepted an invite after 2 days."
- **E-2** 44% of the invites are accepted today.
  - Proof: `sources/request.md` "Today 44% of the invites are accepted, and we send about 160 invites a week."
- **E-3** The reminder must not feel like spam.
  - Proof: `sources/request.md` "Not above 1% of the reminders may end in an unsubscribe."

## KPIs

| ID | Metric | Baseline | Target | By when | How measured |
|----|--------|----------|--------|---------|--------------|
| KPI-1 | Invites that someone accepts | 44% | 55% | 2027-04-30 | Product analytics, invites sent and accepted for each week |

## Guardrails

| ID | Metric | Limit |
|----|--------|-------|
| G-1 | Reminders that end in an unsubscribe | Not above 1% |

## Epic

A person who did not answer an invite gets one reminder after 2 days. More teammates join, which moves KPI-1.

## Stories

### S-1 Remind an invited teammate once

As an invited teammate, I want one reminder, so that I do not miss the invite in a full inbox.

- Traces to: KPI-1
- Evidence: E-1, E-3
- Acceptance criteria:
  - [ ] Given an invite that is open for 2 days, when the daily job runs, then one reminder goes out and `invite.reminder_sent` is recorded.
  - [ ] Given an invite with a reminder, when the job runs again, then no second reminder goes out.
  - [ ] Given an invite that was accepted or withdrawn, when the job runs, then no reminder goes out.
  - [ ] Given a person who unsubscribed, when the job runs, then no reminder goes out.

## Design

- Data: a new field `reminded_at` on the invite.
- Job: once a day, it takes the open invites that are 2 days old and have no `reminded_at`.
- Email: the invite email with a new first line. It has the same unsubscribe link.

## Measurement

| ID | Event or field | Recorded when | New or existing |
|----|----------------|---------------|-----------------|
| KPI-1 | `invite.accepted` and `invite.sent` | Someone accepts or sends an invite | existing |
| G-1 | `email.unsubscribed` with the template `invite-reminder` | Someone uses the link in a reminder | existing |

## Privacy and security

- Personal data: the email address of the invited person. The invite holds it already, and no event holds it.
- Who can see it: the person who sent the invite, and support.
- Kept for: 30 days when nobody accepts the invite, as today.

## Rollout

- First: 50% of the invites for 4 weeks.
- Then: all invites, when KPI-1 is above 50% in the first group and G-1 holds.
- Stop: the Product Lead turns the switch off when G-1 goes above 1%.
- Judge after: 4 weeks. 44% to 55% needs about 253 invites in each group, and each group gets about 80 a week.

## Cost

- Estimate: one engineer for 2 days, about €1.5k. It adds no monthly cost. Cost 1, time to market 1.
- Confirmed by: nobody yet

## NFRs

- Load: the daily job ends in under 5 minutes under 10,000 open invites, measured by the job log.

## Test set

n/a: the reminder goes out or it does not, so the acceptance tests are enough.

## Out of scope

- A second reminder, and a reminder in the app.

## Handoff

- Next step: Gate A. The Product Lead approves this slice before any code.
- After GO: development-agent builds it.
