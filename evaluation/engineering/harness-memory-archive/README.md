# Harness Memory Archive

`2026-12-02-before-claude.json` is the complete case memory as it stood when Claude took over the project: 25 problems and 39 attempts, mostly from Luna and Sol.

The live `harness-memory.json` keeps the same structure as the Self-Improvement Memory it follows ([§3](https://arxiv.org/html/2611.18856v1)): a root cause with its ordered attempts, each holding the change, the prediction, the observed outcome and its provenance. Three things changed.

- **Root causes are reader difficulties.** Each problem states what the reader needs to perceive. Reviewer problems say so.
- **Attempts name no library call.** A change is described by its layer (drawer, library, renderer, review) and its mechanism, so the record stays valid when the plotting API changes.
- **Reader quotes are sources.** A difficulty the reader has stated, with no tested change yet, has `sources` and an empty attempt list.

Left in the archive only: first-panel latency and command-syntax cases for Luna (records 4, 6, 9), acceptance of equivalent command spellings (record 1, now covered by renderer tests), and call-level detail of other records.
