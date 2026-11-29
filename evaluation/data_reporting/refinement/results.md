# Data Figure Refinement

The original prompts, prepared datasets, exact drawing responses and reviewed images are preserved. The three subjects below are development cases. Human decisions continue to apply to the exact images reviewed in Studio.

## Plotting Library

| Figure | What the reader needs to see | Reusable operation | Approved program | Compact recode | Shorter |
|---|---|---|---:|---:|---:|
| Old Faithful | Two peaks separated by a dark band, with clear leaders | Contiguous raster, labeled scale and space around labels | 3,233 B | 700 B | 78% |
| Crossing Chirps | The same time in the waveform and spectrogram, with both headings visible | Reserved heading lane and shared heatmap coordinate mapping | 4,353 B | 2,041 B | 53% |
| 3D K-Means | The same points changing groups as the objective falls | Palette-indexed scatter on matched 3D views | 4,084 B | 1,742 B | 57% |

Exact-command replays of the original Chirps and Old Faithful drafts recovered the hidden waveform labels and leader clearance. The new heatmap operation prevents seams by putting the complete grid in one raster. The Compact recodes keep the measurements, group roles and main visual evidence of the accepted figures. All six final local replay and recode images passed exported label bounds, overlap, coverage and stroke checks. The first two renderer iterations and their artifacts remain in `library-iteration-1/` and `library-iteration-2/`. [Artifact measurements](library-results.json)

## Sol Reviewer

| Human observation | Previous reviewer | Updated reviewer |
|---|---|---|
| Waveform heading and crossing annotation obscured | Found | Found |
| Leader crosses Long Eruptions | Found | Found |
| Redundant Low Density Gap label | Missed | Found |
| Heatmap seams introduced by an edit | Found | Found |
| Gray points hide changes in cluster assignment | Missed | Found |

Both reviewers received the same four archived PNGs and their original objectives. The matching human observations were withheld. The updated reviewer left all five repaired features alone across three accepted controls. It returned `finish` on two controls and proposed a waypoint key on the accepted k-means image. Matching the specific issues improved from 3/5 to 5/5 on these examples. Whole-figure agreement on the accepted controls was 2/3. [Cases and image identities](review_cases.json)

## Sol First Draws

| Case | Initial response | One targeted repeat | Final exact replays |
|---|---|---|---|
| Old Faithful | Live at 21.59 s. Used `fig.heatmap`, retained a redundant gap label. | Live at 21.46 s. The heatmap itself shows the gap. | Both render with legible labels and a continuous grid. |
| Crossing Chirps | Used `fig.heatmap`. A 13-unit caption hit the text-box size check. | Used `fig.heatmap`. A full density unit needed a taller legend heading. | Both render. The waveform heading and crossing time are visible. The repeat puts one sweep label close to the lower axis. |
| 3D K-Means | Used `p.scatter` with assignments. A one-line key hit the minimum block height. | Used `p.scatter` with color roles. The helper expected literal ink strings. | Both render with assignment colors. Some left/right captions disagree with the rendered projection. |

The API now handles all four saved failure cases without changing the model output. Data polylines retain their vertices when a same-color label is nearby. The two live Old Faithful figures and four offline recoveries are distinct outcomes. Helper adoption was 6/6. Fresh successful renders were 2/6 with the renderer version available to each request. The final renderer exported 6/6 responses in exact replay. The code savings above compare hand-authored programs using different APIs. These tests provide no estimate of model speedup or slide acceptance on unseen prompts. [Sol’s visual report](../../report/authors/data-figure-refinement-1.png)

The next transfer check should freeze the final renderer and compare unseen reports that use a regular grid and categorical states, with an equal-size no-helper arm. Verify that literal findings describe the plotted coordinates and that a reader can follow the decisive element across views. Track live rendering, use of the helper, generated code and the reader-facing result separately.
