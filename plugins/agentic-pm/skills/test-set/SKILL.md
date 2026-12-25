---
name: test-set
description: Use when a Product Slice has a target under "Test set", to write the test cases, judge outputs, or improve the build in rounds. Also says how to use Promptfoo, HALO and other eval tools with the cases.
user-invocable: false
---

# Test set

Some outputs are not simply right or wrong for everyone: AI answers, matches, or files from outside. For these, one test for each criterion is not enough. A test set has 20 to 50 cases, a target, and rounds that make the build better.

`${CLAUDE_PLUGIN_ROOT}/scripts/test_set.py` keeps the cases, runs them and decides. Do not count or decide yourself.

## Write the cases (qa-agent)

1. **List the topics first.** Read the findings, the slice ("Good means" and "Never"), the known problems and the edge cases. Each topic is one way in which the input or the user differs, such as "missing cost basis". Do not start with cases: they would all look the same.
2. **Write 2 to 5 cases for each topic,** 20 to 50 in all. Give at least one case to each main finding. Mix easy, normal and difficult ones, as in real use. Include inputs that the feature must refuse.
3. **Say where each case comes from** in `from`: a finding (`E-3`), a person or a role, a failure (`round 2`, `Gate B`), or `made up`. Prefer real situations. Never copy real customer data: keep the shape, and change the names and numbers.
4. **Choose the strictest check that is fair.** `is` for one right output, `contains` and `not` for parts of it, one on each line. Use `judge` only when a person has to read it. Then `expected` says what a good output does, so that two people would give the same mark.
5. **Set `must pass` to `yes`** for each case under "Never" in the slice, and for no other.

Write a CSV with the columns `about,from,input,check,expected,must pass` to `test-set/held-back/new.csv`. The script gives the IDs and holds back one case in three.

## Held-back cases

The agent that builds never sees them. They show if a change helps in general, or only fits the known cases. So:

- development-agent does not open `test-set/held-back/`. A hook stops it.
- Whoever sees them does not tell development-agent what is in them. Not the input, and not the reason why one fails.
- When a held-back case fails, add new cases about its topic. Do not move it.

## Judge outputs (qa-agent)

Read each output with the result `open` in the newest `results-<n>.csv` and `held-back/results-<n>.csv`. Mark it `pass` or `fail`. There is no "almost". Compare it with `expected` and "Good means", and with nothing else.

Write `test-set/held-back/marks.csv` with the columns `case,result,failure,note`. `failure` is a short name for what went wrong, such as "leaves out a position". Use the same name for the same problem: the script counts them, and the biggest one is the next change.

Your marks are a first pass. The person under "Judged by" reads the outputs too, and their mark wins. If the two differ on more than one in ten, change how `expected` is written, not the person's mark.

## Improve in rounds (development-agent)

- **One change in each round,** aimed at the failure that the script names. With two changes, nobody knows which one helped.
- **Fix the cause.** Never write code that knows a case, its ID or its exact input.
- **Read the failed outputs** in `test-set/results-<n>.csv` before you change something. Say in one line what you expect to get better.
- **Undo means undo.** When the script says so, run the `git revert` that it prints, before the next change.
- A model that writes the output does not always write the same. The cases then run three times (`--times 3`), and a case passes only when it passes each time.

`Keep` needs more known cases that pass, no fall in the held-back score, and no new failure in a case that must always pass. After three rounds with no gain, stop. A person decides what is next.

## Run one case (development-agent)

Add a small command to the repository's tests that takes the input as its last argument and prints what the user would get. No debug text. Use the feature's real code, with the switch on. Write the command behind `- Run a case:` in `delivery-evidence.md`, for example `python3 -m tests.run_case`.

## Other tools

Use them when the team has them, or asks. None is needed.

- **Promptfoo:** `test_set.py promptfoo <feature> <repository>` writes a config with the known cases, and prints the command. Its web view helps to compare outputs side by side.
- **HALO** reads the traces of an agent and says what fails often. It needs OpenTelemetry traces as JSONL and an API key: `pip install halo-engine`, then `halo traces.jsonl -p "Find the errors that come back"`. It sends the traces to a model provider, so give it only runs on made-up cases. Each finding is one idea for a round.
- **evals-skills** (`ai-evals-course/evals-skills`) goes deeper: error analysis, and a judge that is checked against people. The team lists it for `qa` with `/agentic-pm:setup`.
- **Datadog** and other monitoring tools show failures after the go-live. Each one is a new case.
