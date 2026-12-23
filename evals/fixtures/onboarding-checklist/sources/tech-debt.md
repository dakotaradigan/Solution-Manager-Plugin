# Tech debt list, 2026-11-28

| Item | Effect | Rough size |
|------|--------|------------|
| CSV import reads the whole file into memory | Import fails on files over 5 MB, without a message | 6 weeks |
| Two email templates for the same invite | Confusing text, no failures | 2 days |
