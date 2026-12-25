# Test set: transition-intake

- Cases: 41. 25 come from people and research, 16 are made up.
- Held back: 13. The development agent sees only the other 28.
- Target: 90% of the known cases and of the held-back cases. 10 cases must always pass.
- Checked by: Transition analyst (sample)
- Outputs read by a person: n/a: a script can check every case

## Rounds

| Round | Change | Known cases | Held-back cases | Decision | Commit |
|-------|--------|-------------|-----------------|----------|--------|
| 0 | First version | 20 of 28 | 9 of 13 | Baseline | rounds/0-files.py |
| 1 | Find the header below other lines | 23 of 28 | 11 of 13 | Keep | rounds/1-files.py |
| 2 | Leave out symbols that we do not know | 23 of 28 | 10 of 13 | Undo: a case that must always pass fails | rounds/2-files.py |
| 3 | Leave out the lines with a total | 26 of 28 | 13 of 13 | Keep | n/a: reference build |
