# Drawing journal

Each entry follows a drawing problem across revisions. Keep the user's observation, an example that reproduces it, the reason for the edit, what happened on inspection, and the next judgment to make. Add later findings to the same entry. Keep only the currently useful guidance in the drawer's instructions and API reference. We make edits by hand and compare saved figures in the studio. This adapts the improvement-history idea from [Self-Improvement Memory Enables Continual Recursive Self-Improvement](https://arxiv.org/html/2611.18856v1).

## Smooth curves at low generation cost · November 27, 2026

**User note.** Use a denser sample rate in plots. Polish matters, and evaluating more points locally should add little rendering time.

**Diagnosis.** The previous plot instructions asked for a few representative coordinates. Matplotlib connects them with straight segments. Asking the model to spell out a longer array would spend more of the wait on text generation.

**Hand edit.** Give the drawer a short formula-and-domain command for continuous curves. The renderer evaluates it at 1,025 positions, including both endpoints. The count is a starting choice for typical plots at studio size. Discrete observations retain their original coordinates. The supported expression syntax and a worked command are in [the drawing API reference](drawing-api.md).

**Review case.** Open *Curve sampling comparison* in the studio library. Both panels depict the same unit-amplitude, one-second sine wave. Look at the crest and trough and at the transition through the zero crossing. For a future change, compare the same passage and axes.

**Local evidence.** In one alternating-order check, six uncached renders per panel after warm-up had median times of 19.88 ms for nine explicit points and 20.20 ms for the formula. These timings cover local SVG rendering. End-to-end inference timing and the user's visual verdict are still open.

## A figure that can carry a slide · November 27, 2026

**User note.** Take the visual parts of the GPU references as the standard. A reader should see both what the algorithm does and what its data structures contain at that moment. A difficult subject merits the context and reasoning needed to explain it.

**Hand edit.** Draw a matched example with identical point IDs and a single query. Use one color for the visited route and another for the query, then show the exact work at the leaves. The app now gives its artwork an independent white page, exports portable SVG and PNG, and can render a labeled tree with node payloads. The drawer's instructions ask for corresponding geometry, state and outcome. Codex defaults to medium reasoning effort.

**Review case.** [Hand-drawn slide](examples/octrees/octree-and-bvh.png) and [explanation for the eventual agent trial](examples/octrees/description.md). Inspect whether B can be traced from the orange query box through both memory layouts without a presenter. This is a manually authored reference. The agent comparison awaits feedback on the figure.

**Read-through revision.** The reader liked the headline but mistook point IDs for box corners and the query for a possible obstacle. The octant numbers looked like stages of refinement. Preserve the headline in Title Case. Let the subtitle explain the search problem. Introduce the point symbols and query before either diagram. Draw clearance around each point group, label the two leaf lists, and align the octree's memory entries with the lower and upper spatial layers. The shared PNG and its figure-specific Markdown link are the review artifacts for this round.

**Second read-through.** The empty region between BVH boxes raised the decisive question. Draw a second query there and follow it through the two child tests. Keep each structure’s picture, stored state and outcome on a single row. Drop the subtitle and the ambiguous line swatch. Pair bold labels with stable group colors. Introduce a reusable exploded 3D grid with visible X, Y and Z axes, and choose cell addresses that read left to right on the page. The reference PNG now uses the same layer renderer available to the drawer.
