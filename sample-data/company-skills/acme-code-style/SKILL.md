---
name: acme-code-style
description: Code style for Acme's Python services. Use before you write or review Python code.
---

# Acme code style

- Every new Python file starts with a docstring. Its last line names the team that owns the file, for example `Owner: Transition Desk`.
- Use the standard library only. If a story needs a new package, do not add it. Record it under Known issues.
- An error message names each field that is wrong.
- A test name starts with its story: `test_s2_unmapped_position_listed_for_review`.
