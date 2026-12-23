---
name: acceptance-tests
description: Use when turning Product Slice acceptance criteria into tests or checks, or when verifying them. Maps each Given/When/Then criterion to one named test and one row of delivery evidence.
user-invocable: false
---

# Acceptance tests

Every acceptance criterion in the Product Slice becomes exactly one row in `delivery-evidence.md`, backed by one named test or check. This is how QA results trace to stories.

## Map a criterion to a test

| Criterion part | Test part |
|----------------|-----------|
| Given ... | Arrange: build the starting state (fixture, sample file, seeded data) |
| When ... | Act: call the interface, submit the form, run the job |
| Then ... | Assert: check the observable result, not internals |

- Name the test after the behavior: `test_<story>_<behavior>`, for example `test_s2_unmapped_position_listed_for_review`. The story ID in the name makes the trace obvious.
- One criterion, one test. If a criterion needs two tests, the criterion is two criteria: say so in Known issues.
- Edge-case criteria (empty input, wrong format, missing field) need a test with that exact input.
- Test with the feature switch on. Also keep one test with the switch off that shows the old behavior.
- Use the project's test framework and command from `product/team-context.md` (Systems and code). Do not add a framework the project does not use.

## When there is no code

A criterion can be about a document, a process or a configuration. Then the check is a written, repeatable procedure: what to open, what to do, what you must see. Put it in `build/checks.md` in the feature folder and cite its heading as the evidence. A check is as binding as a test.

## Evidence row

```
| S-2 | Given an unmapped position, when parsing ends, then it is listed for review | pass | test_s2_unmapped_position_listed_for_review |
```

- Criterion: the criterion text, shortened only if it stays unambiguous.
- Result: `pending` (built, not verified), `pass` or `fail`. Nothing else.
- Evidence: test name, check heading, log line or screenshot path. Never "manual" with no detail.

## Verifying (qa-agent)

- Run the tests yourself from a clean checkout of the branch. Never trust a result you did not reproduce.
- Read each test and confirm it really asserts the criterion. A test that passes but checks something else is a `fail`, with the reason in Known issues.
- Check each NFR the way its Measurement says. If you cannot measure it, record that in Known issues and do not claim a pass.
