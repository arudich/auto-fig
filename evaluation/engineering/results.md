# Which Drawing Operations Help Luna?

Luna’s strongest gains came when one short command delegated both the calculation and the picture to the renderer. A density shaded to a cutoff and the height of its integral stayed mathematically consistent. A two-by-two matrix determined every direction and length in a four-stage SVD. Providing lower-level drawing helpers alone produced almost no change in median latency on the four matched tasks.

## Two repeated comparisons

Seconds from request start to the first rendered server panel. Each cell shows the original run and one fresh repetition. The native CDF and computed SVD reached the same first-panel conclusion on both attempts.

| Task | Luna with original instructions | Luna with the revised library and instructions | What the reader actually sees |
|---|---:|---:|---|
| Cumulative probability | 13.40 / 12.59 s | **2.24 / 3.34 s** | One cutoff ends the shaded density area and identifies its accumulated probability. The first baseline omitted the area. The second baseline eventually drew both views. [Revised PNG](runs/cdf--luna--native.png) · [Repeated PNG](repeats/cdf--luna--native.png) |
| Singular value decomposition | 22.78 / 20.73 s | **2.41 / 2.31 s** | Matching vectors pass through alignment, stretch and output orientation. Both revised first panels use the numerical matrix operation. The first baseline drew nonperpendicular output marks. The second chose a symmetric matrix despite the prompt. [Revised PNG](runs/svd--luna--discovery.png) · [Sol baseline PNG](runs/svd--sol--baseline.png) |

The first revised CDF took 75 output tokens versus 652 on the original baseline. Its repeat took 78 versus 743. The first revised SVD finished in 83 output tokens. On the repeat, Luna followed the correct first SVD panel with two redundant, less consistent diagrams and an invalid operation. First-panel speed reproduced; finished-figure quality did not. [SVD repeat PNG](repeats/svd--luna--discovery.png)

## Four tasks under the same instruction changes

These are the first attempts on CDF, SVD, k-d tree and pipeline. Scores sum four visual reviews, each worth 0–2 in each dimension. Median first-panel time excludes missing panels. A partial response can produce a PNG.

| Luna condition | Clean completion | PNGs | Median first panel | Fidelity / 8 | Evidence / 8 | Legibility / 8 |
|---|---:|---:|---:|---:|---:|---:|
| Original | 3/4 | 4/4 | 19.65 s | 4 | 4 | 3 |
| Add frame, curve, arrow and grid helpers | 2/4 | 4/4 | 19.66 s | 5 | 6 | 4 |
| Same helpers, ask for a deciding example and a numerical check | 4/4 | 4/4 | 19.90 s | 3 | 3 | 5 |
| Same helpers, ask for the shortest program and fewer recap panels | 0/4 | 1/4 | 27.62 s (one PNG) | 0 | 0 | 0 |

None of the four helper-only programs called the new helpers. The deciding-example instruction yielded four complete streams but also a k-d tree that pruned a branch crossed by its query and reported a point outside the box. The compact instruction produced two syntax/format failures, a malformed search picture and one overlong stream. Neither suffix was promoted. [Reviewed cells with individual reasons](reviews.csv) · [Frozen instructions](contracts)

## Model differences and transfer

- **Pipeline scheduling.** Terra selected the schedule component. Its first panel appeared at 4.05 s, and the two-panel figure completed at 6.88 s. Five-cycle latency, one completion per cycle, and an idle execute slot can each be read directly from the grid. With identical instructions Luna hand-wrote two grids, clipped the completion cycles and painted a wait and execute into the same cell. Its first panel arrived at 11.83 s. The library can express the mechanism. Luna’s choice of representation remains a problem. [Terra PNG](runs/pipeline--terra--native.png) · [Luna PNG](runs/pipeline--luna--native.png)
- **SVD model controls.** Sol’s original custom diagram was mathematically coherent and took 37.92 s. Terra’s 23.94 s baseline printed singular values for the wrong matrix. After seeing the computed API, Terra sent a valid nonsymmetric matrix but put the component name in the operation field. The parser now accepts that unambiguous shorthand. Its saved output renders correctly on offline replay. [Terra baseline PNG](runs/svd--terra--baseline.png) · [Recovered Terra PNG](replays/svd--terra--computed.png)
- **Optimization examples.** Luna’s particle trajectory shows movable waypoints and fixed endpoints. The segment-check comparison repeats the same collision, and the cost caption obscures which terms are penalized. The L-BFGS drawing initially failed on an SVG arrow marker. Its offline replay still labels a descent-pointing arrow as the gradient and leaves the computed search direction unjustified. Neither meets the target. [Trajectory PNG](runs/particle-trajectory--luna--computed.png) · [Recovered L-BFGS PNG](replays/lbfgs--luna--computed.png)
- **Three reserved transfer prompts.** Quantization gives four correctly placed levels and a checkable signed error, with a misplaced output label. Finite-volume flux has the correct cancellation equation but its arrows both point into the face. Sparse elimination failed to render and its proposed numbers would produce no fill. These ran on the intermediate computed contract before the capability index. They do not establish the final contract’s holdout performance. Seventeen reserved prompts remain untouched by inference. [Quantizer PNG](runs/quantization--luna--computed.png) · [Flux PNG](runs/conservation-flux--luna--computed.png)

## What shipped

The general drawing API now includes **accumulation** for any scalar rate integrated from a known starting point, **linear-map** for transformations, projections and principal directions, and **schedule** for time-aligned activities. A vector coordinate frame, dense sampled paths, arrows and bounded grids remain available for custom figures. Ordinary plots can mark a value or shade a subinterval. A short capability index appears with the full API. Operation-specific contracts retain their smaller vocabulary. [Drawing API](../../drawing-api.md)

The renderer also accepts caret powers, literal font families and safe local arrowheads. It recognizes start coordinates on line marks and normalizes the panel-kind shorthand before validation. Four saved, previously rejected commands now render offline. Their original scores remain failures. Recovery verifies compatibility, while mathematical quality still varies. [Offline replays](replays)

## Scope and measurement

37 authorized live turns covered nine distinct prompts, including repetitions. Luna ran 32, Terra four and Sol one. There were **21 clean completions, nine partial figures and seven attempts without a saved PNG**. Two overlong streams were interrupted during HTTPS reads and their in-memory timings and output were unavailable. The local macOS/Linux trial runner now enforces a 90-second inference deadline, retains partial commands and avoids duplicate requests for existing trial records. Export time is outside the latency numbers. Median local rendering time across 38 recorded panels was **137 ms**. Usage was available for 28 turns and totaled 83,266 input and 32,968 output tokens. These counts cannot determine the subscription allowance consumed.

The rubric and pilot topics were selected before the first calls. Reviews inspect actual PNGs and check mathematical claims against their commands. Scores reflect one unblinded reviewer. Most cells have one draw; two comparisons have two. Model effort used provider defaults except Luna used its low-effort setting. Requests sometimes ran concurrently. Replicates used frozen instructions with the final compatible renderer. No estimates of population speed or model ranking follow from this sample. The bank contains 34 brief, 34 explanatory and 32 visually directed prompts across ten domains. Criteria stay outside the model input. [Design and run order](design.md) · [Full bank](prompts.json)

The next experiment with the clearest hypothesis is **representation selection**. Freeze the current library and compare the full catalog against a small operation-based shortlist on fresh tasks where either a computed component or a custom scene could work. Score the independent example, the first panel, and the finished figure separately. That tests whether Luna can pick a reliable computation while preserving freedom to draw a genuinely different picture.
