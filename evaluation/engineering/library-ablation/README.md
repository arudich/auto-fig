# Library Ablation

The plotting library is judged by what it changes for the drawer: the same prompt is drawn with and without it, and time, tokens, first-draw figures and clarity are compared across prompts.

- `run.py STUDY --prompts ... [--arms studio current core primitives] [--models claude sol]` draws each prompt once per arm and model and saves every attempt, including failures, in `STUDY/runs`. `--replay` renders each rejected output again with the current renderer as a separate `--replay` record. It makes no model call.
- `export.py STUDY` writes a PNG for each record that has panels. Run it outside the restricted worker.
- `run.py --effort low` changes Claude's effort; `--thinking` also saves Claude's summarized thinking for diagnosis.
- `layout_audit.py` reports text drawn over text, text cut by an edge and word counts for a vector panel. `/glance.html?study=STUDY` shows the figures one at a time in shuffled order with their source hidden, and saves the reader's glance score out of 5, with an optional note, in `STUDY/glances.jsonl`.
- `STUDY/contracts` holds the contract text for arms other than `current`. `STUDY/notes.json` holds the findings, limits, the inference each prompt should give the reader, and Claude's engineering grade for each figure. `STUDY/judgments.jsonl` holds the reader's notes from the results page.
- Results page: `/ablation.html?study=STUDY`.

## Studies

| Study | Question | Result |
|---|---|---|
| `pilot-1` (2026-12-02) | Six new development prompts × current contract, short core, primitives only × Claude Opus 5.5 medium and Sol. | Against primitives only, the current contract took Claude a median 45% less time and 42% fewer output tokens (5 of 6 prompts lower); Sol 19% and 18% (4 of 6). The renderer rejected 4 of Claude's 6 current-contract commands and none of Sol's 18. Engineering reading of clarity: Claude 1, 1 and 5 of 6 clear for current, core and primitives; Sol 4, 5 and 4. Claude spend $1.51. |
| `pilot-1b` (2026-12-02) | The same prompts with the current contract after four changes: weighted row inside a row list, chart with only shared marks, per-view values under `view`, tight key rows, and a contract sentence that says the renderer sets the size of matched views. | Claude 5 of 6 figures on the first draw (was 2 of 6); Sol 6 of 6. Engineering reading of Claude's figures: 0 of 6 clear. Claude spend $0.49. |
| `thinking-1` (2026-12-02) | Diagnostic: four Claude draws with summarized thinking saved (`run.py --thinking`). | About 65% of Claude's time is thinking before the first character: choosing and checking the worked example, and working out coordinates so labels do not collide. Claude spend $0.34. |
| `pilot-2` (2026-12-02) | Six fresh development prompts × refined core (`core2`), short core, primitives only, and refined core plus a compute-in-program line (`core3`) × Claude medium and Sol. | Claude: 6 of 6 figures with the refined core (4 of 6 with the short core), a median 0.82× the time and output tokens of primitives (5 of 6 lower). Sol flat. New calls used in 12 programs: text weight 12, box 2, node 1, link 0, views 0. The compute line was slower for both drawers and is not adopted. Claude spend $1.77. |
| `pilot-2-low` (2026-12-02) | The refined core on the same prompts with Claude at low effort. | 6 of 6 figures in a median 11 s (0.42× medium effort, lower on 6 of 6). One figure has wrong central evidence. Claude spend $0.15. |
| `pilot-3` (2026-12-02) | The six `pilot-2` prompts redrawn with the `studio` arm: the contract Review Studio sends for a new figure, after the reader approved five standards from the glance notes. | Claude 5 of 6 figures (one passed a weight word to a fitted text box; fixed and replayed), median 32 s; Sol 6 of 6, 21 s. Reader glance scores: Claude 4.4 on 5 figures (3.4 on the same prompts in `pilot-2`; up on 4, down on 1), Sol 4.67 (4.5 before). Development check only. Claude spend $0.45. |
| `pilot-4` (2026-12-02) | Transfer check: six fresh development prompts × `studio` and primitives only × Claude medium and Sol, both arms with the approved rules. | Claude: studio 0.74× the time of primitives, lower on 6 of 6; figures on the first draw 3 of 6 against 5 of 6 (palette entry passed as a color; a variable with a value in the headline; both now accepted, all four replay). Sol: 0.90× the time, 6 of 6 in both arms. Reader glance scores: Sol 5.0 studio and 4.67 primitives; Claude 4.33 studio and 4.0 primitives (studio higher on 4 prompts, lower on 1). Claude spend $1.10. |

## What Is Established and What Is Not

- **Engineering guarantee:** the four accepted spellings render, with regression tests. Three of the seven rejected Claude outputs in `pilot-1` render on offline replay.
- **Measured, small sample:** the library shortens Claude's draws. For Sol the saving is smaller and mixed.
- **Hypothesis:** composition blocks (step cards, tables) pull Claude toward text, and helper-placed charts collect label collisions, because the drawer does not see where the helper puts its marks. The reader has not judged these figures. A decline in rejections on the prompts that revealed them is a development result.
- **Unknown:** transfer to other prompts; whether a contract with only custom drawing and a few helpers keeps the speed and restores clarity for Claude; the reader's own ranking of these figures.
- **Reader direction (2026-12-02):** the reader agreed that the primitives-only figures looked better overall in `pilot-1`, and asked to develop the library from the short core with the fewest input and output tokens, because the time saved matters. The reader also noted that a different choice of explanation (two trees or four) is probably noise and not a library effect.
- **Measured after that, small sample:** the refined core removes the first-draw rejections seen with the short core and keeps Claude about 18% faster than primitives. Low effort cuts Claude's time by more than half with at least one figure whose evidence is wrong.
- **Reader glance scores, `pilot-2` (46 figures, out of 5):** Sol 4.5 to 4.7 in every arm; Claude 3.7 primitives, 3.3 refined core, 3.8 short core (4 figures), 3.0 compute line. The drawer difference is about one point. The contract difference for one drawer is within noise. The notes are classified in `evaluation/feedback/style-proposals/2026-12-02-glance.md`.
- **Unknown:** the reader's glance scores for `pilot-2-low`; whether box, node and link earn their place (link was never used); how to recover the larger saving of the full contract without its text cards.
