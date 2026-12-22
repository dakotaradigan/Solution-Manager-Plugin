---
name: agentic-pm:status
description: Show the funnel - every feature, its stage, its gates - and check each feature's handoff files for gaps, broken traces and skipped gates.
allowed-tools: Read, Glob, Grep, Write, Bash
user-invocable: true
---

# Status

A view of the whole funnel, plus a health check on every handoff.

## Steps

1. **Load the rules.** Load the `operating-rules` skill.

2. **Read** `product/funnel.md`. Get every feature's stage from the files:
   ```
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_handoffs.py --stages product/features --json
   ```

3. **Check each open feature.** Skip closed ones. Run:
   ```
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_handoffs.py product/features/<feature-slug>
   ```
   The checker finds missing sections, unfilled placeholders, broken traces, bad bands and score math, gates signed by an agent, RELEASE with failed results, build work without a Gate A GO, a merge by an agent, and Gate B results whose Met or Held does not match the numbers.

4. **Reconcile.** If `funnel.md` disagrees with the files on disk, the files win. Update `funnel.md` and say what changed.

5. **Report** in this shape:

   ```
   FUNNEL
   | Feature | Stage | Gate A | Gate B | Next step | Issues |

   ISSUES
   <feature>: <code> <file> <message>

   WAITING ON A HUMAN
   - <feature>: Gate A / Gate B / Merge / Release
   ```

6. **Suggest one next step**, the one closest to a gate.
