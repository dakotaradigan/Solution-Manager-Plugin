---
name: agentic-pm:status
description: Show the funnel - every feature, its stage, its gates - and check each feature's handoff files for gaps, broken traces and skipped gates.
allowed-tools: Read, Glob, Grep, Write, Bash
user-invocable: true
---

# Status

A view of the whole funnel, plus a health check on every handoff.

## Steps

1. **Read** `product/funnel.md` and list the folders in `product/features/`.

2. **Check each feature.** Run:
   ```
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_handoffs.py product/features/<feature-slug>
   ```
   The checker finds missing sections, unfilled placeholders, stories that do not trace to a KPI or evidence, score math errors, and build work without a Gate A GO.

3. **Reconcile.** If `funnel.md` disagrees with the files on disk, the files win. Update `funnel.md` and say what changed.

4. **Report** in this shape:

   ```
   FUNNEL
   | Feature | Stage | Gate A | Gate B | Next step | Issues |

   ISSUES
   <feature>: <code> <file> <message>

   WAITING ON A HUMAN
   - <feature>: Gate A / Gate B / Merge / Release
   ```

5. **Suggest one next step**, the one closest to a gate.
