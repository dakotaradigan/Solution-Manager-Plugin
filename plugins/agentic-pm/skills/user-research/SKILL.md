---
name: user-research
description: Use when only people can close a gap. Gives the format and the rules for an interview guide, for a test plan of a prototype, and for the notes that come back.
user-invocable: false
---

# User research

You prepare the talk. A person has it. Never make up an answer, a participant or a result.

## Interview guide: `interview-guide.md`

```
# Interview guide: <what we want to learn>

- Risk: <what we believe, the finding or gap it comes from, and what goes wrong if it is not true>
- People: <how many, which role, and where to find them>
- Changes our mind: <the answer that would make us stop or choose another way>

## Questions
1. ...

## Notes
<role, group, date, exact words. No names. One file for each person, in research/>
```

- **People.** Start with the voice that nobody heard, and with someone who said no: a lost deal, a user who left. Plan 5 for each group. Stop when two in a row tell you nothing new.
- **Questions.** Five to seven, for 30 minutes. Ask about the last time, not about the future. Do not show your idea before the end.

| Ask | Do not ask |
|-----|------------|
| "Tell me about the last time you sent a request." | "Would you use a form?" |
| "What did you do then? What did it cost you?" | "Is that a big problem?" |
| "What did you try before?" | "Do you like this idea?" |

## Test plan: `prototypes/test-plan.md`

```
# Test plan: <the question that the prototypes answer>

- People: <5 who do this work today, and where to find them>
- Pass: <a number, for example: 4 of 5 finish task 1 without help in 10 minutes>

## Tasks
1. <a goal, with real data. Not a click path>

## Watch
<where they stop, what they expect, what they say. Do not help and do not explain>
```

- **One task for each KPI** that the option must move: "Send this household's request", not "Press Add account".
- **Set the pass mark before the first test.** Afterwards, every result looks good.
- **Compare options fairly.** Same tasks, and change which option comes first.

## Results: `prototypes/<option>/test-notes.md`

- One line for each person: role, task, finished or not, time, exact words.
- Write "3 of 5", never "60%". Five people show you the problems. They do not prove that a KPI will move.
- Say if the pass mark was met. If not, fix the prototype or choose another option.
