# Library Ablation

The plotting library is judged by what it changes for the drawer: the same prompt is drawn with and without it, and time, tokens, first-draw figures and clarity are compared across prompts.

- `run.py STUDY --prompts ... [--arms current core primitives] [--models claude sol]` draws each prompt once per arm and model and saves every attempt, including failures, in `STUDY/runs`. `--replay` renders each rejected output again with the current renderer as a separate `--replay` record. It makes no model call.
- `export.py STUDY` writes a PNG for each record that has panels. Run it outside the restricted worker.
- `STUDY/contracts` holds the contract text for arms other than `current`. `STUDY/notes.json` holds the findings, limits, the inference each prompt should give the reader, and Claude's engineering grade for each figure. `STUDY/judgments.jsonl` holds the reader's notes from the results page.
- Results page: `/ablation.html?study=STUDY`.

## Studies

| Study | Question | Result |
|---|---|---|
| `pilot-1` (2026-12-02) | Six new development prompts × current contract, short core, primitives only × Claude Opus 5.5 medium and Sol. | Against primitives only, the current contract took Claude a median 45% less time and 42% fewer output tokens (5 of 6 prompts lower); Sol 19% and 18% (4 of 6). The renderer rejected 4 of Claude's 6 current-contract commands and none of Sol's 18. Engineering reading of clarity: Claude 1, 1 and 5 of 6 clear for current, core and primitives; Sol 4, 5 and 4. Claude spend $1.51. |
| `pilot-1b` (2026-12-02) | The same prompts with the current contract after four changes: weighted row inside a row list, chart with only shared marks, per-view values under `view`, tight key rows, and a contract sentence that says the renderer sets the size of matched views. | Claude 5 of 6 figures on the first draw (was 2 of 6); Sol 6 of 6. Engineering reading of Claude's figures: 0 of 6 clear. Claude spend $0.49. |

## What Is Established and What Is Not

- **Engineering guarantee:** the four accepted spellings render, with regression tests. Three of the seven rejected Claude outputs in `pilot-1` render on offline replay.
- **Measured, small sample:** the library shortens Claude's draws. For Sol the saving is smaller and mixed.
- **Hypothesis:** composition blocks (step cards, tables) pull Claude toward text, and helper-placed charts collect label collisions, because the drawer does not see where the helper puts its marks. The reader has not judged these figures. A decline in rejections on the prompts that revealed them is a development result.
- **Unknown:** transfer to other prompts; whether a contract with only custom drawing and a few helpers keeps the speed and restores clarity for Claude; the reader's own ranking of these figures.
