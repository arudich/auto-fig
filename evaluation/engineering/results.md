# Which Drawing Operations Help Luna?

Luna’s strongest gains came when one short command delegated both the calculation and the picture to the renderer. A density shaded to a cutoff and the height of its integral stayed mathematically consistent. A two-by-two matrix determined every direction and length in a four-stage SVD. Providing lower-level drawing helpers alone produced almost no change in median latency on the four matched tasks.

## Development and transfer

[![Three ways to draw, measured on development and new prompts](../report/authors/selection-1.png)](../report/authors/selection-1.png)

Across **34 additional Luna turns**, shorter instructions alone were unreliable. In the nine-topic experiment, the full catalog produced six first panels and one strict success. A compact field guide produced four first panels and zero strict successes. A strict success requires a complete stream, full mathematical fidelity and visible evidence, and legibility of at least 1/2. Two prompts produced panels in both arms. Comparing the available-time medians alone would reward missing drawings. [Sol’s nine-topic plot](../report/authors/comparison-1.png) · [Per-figure reviews](round2/reviews.csv)

Two reusable operations changed what Luna needed to generate. **Sampled signals** takes the continuous functions and the clock and computes the observations and residual. **Changing links** takes the nodes and successive edge sets and places the arrows, preserving node positions. In the four-topic development comparison, the full catalog passed 1/4, the shortlist 3/4, and the data payload 3/4. Median times to the first panel were 16.19 s (four images), 20.69 s (three images), and 3.69 s (four images). The payload bundle also introduced a constructor for frequency replicas. The measurements cannot isolate the effect of the shorter contract from the effect of that constructor. [See the copy-on-write example](payload/copy-on-write--luna--payload.png)

The streaming breakdown explains the speed difference. On copy-on-write, first text arrived at 0.83 s with the full catalog and 0.94 s with the payload. The first figure arrived at 16.15 s and 2.48 s respectively. Local rendering took 134 ms and 49 ms. Most of the saving came after the first text, while receiving the command. Aliasing went the other way: first text took 3.52 s with the payload, enough to erase its shorter command advantage. The measured intervals cannot identify provider-internal reasoning time. [Sol’s measured latency breakdown](../report/authors/latency-1.png)

The two new prompts tested transfer. Both contracts used the computed library successfully on the pointer redirect. The full catalog drew a correct encoder figure in 2.34 s and later failed on trailing output. The payload produced correct wave expressions with conflicting command metadata and showed nothing. **Both arms passed 1/2.** The general studio contract now exposes the two operations. Payload routing remains an experiment because its promotion criterion required two strict successes. [Transfer design](confirmation/design.md) · [Actual pointer figure](confirmation/image-handles--luna--current.png)

Parser fixes recovered five of eight rejected streams from the nine-topic experiment without new inference. Only two of those five earned full fidelity and evidence: the recursive Bézier construction and work stealing. Later offline fixes recovered both the rejected encoder and an overlong union–find heading. The encoder is now a clear worked example. The union–find arrows still point past the root. All original live failures retain their original scores. [Recovered encoder](transfer-replays/shaft-encoder--luna--payload.png) · [Recovered Bézier construction](round2-replays/bezier--luna--fieldguide.png)

Each new cell had one turn and one unblinded reviewer. Fourteen of the bank’s original twenty reserved prompts remain unused. The transfer prompts about an encoder and image handles were written separately. The atlas includes past and present runs, individual timing and scores, failed trials, report-generation overhead, and offline replays. [Full visual report and atlas](../report/README.md)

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

## Scope and measurement of the first study

37 authorized live turns covered nine distinct prompts, including repetitions. Luna ran 32, Terra four and Sol one. There were **21 clean completions, nine partial figures and seven attempts without a saved PNG**. Two overlong streams were interrupted during HTTPS reads and their in-memory timings and output were unavailable. The local macOS/Linux trial runner now enforces a 90-second inference deadline, retains partial commands and avoids duplicate requests for existing trial records. Export time is outside the latency numbers. Median local rendering time across 38 recorded panels was **137 ms**. Usage was available for 28 turns and totaled 83,266 input and 32,968 output tokens. These counts cannot determine the subscription allowance consumed.

The rubric and pilot topics were selected before the first calls. Reviews inspect actual PNGs and check mathematical claims against their commands. Scores reflect one unblinded reviewer. Most cells have one draw; two comparisons have two. Model effort used provider defaults except Luna used its low-effort setting. Requests sometimes ran concurrently. Replicates used frozen instructions with the final compatible renderer. No estimates of population speed or model ranking follow from this sample. The bank contains 34 brief, 34 explanatory and 32 visually directed prompts across ten domains. Criteria stay outside the model input. [Design and run order](design.md) · [Full bank](prompts.json)

The follow-up hypothesis was **representation selection**. Freeze the current library and compare the full catalog against a small operation-based shortlist on fresh tasks where either a computed component or a custom scene could work. Score the independent example, the first panel, and the finished figure separately. That tests whether Luna can pick a reliable computation while preserving freedom to draw a genuinely different picture.

## Standalone-slide calibration

[Visual project handoff](../report/progress.png). Nineteen of the 100 bank topics have had a live engineering trial. Extra transfer and diagnostic prompts sit outside that count. Technical scores describe the stream, math, evidence and legibility. Whether a reader would present the figure as-is is a separate outcome. Both specimens use identical saved Luna commands. The reviewer prediction was recorded before the reader answer. [Calibration record](slide-calibration.json)

- **Two fresh transfer probes, four Luna turns.** Both contracts drew five distinct sine/cosine observations. The full-catalog title said four. On the three-reference snapshot, the compact figure showed the correct pointers at each moment. The prompt left mutation timing ambiguous, so the arrows alone cannot settle whether the snapshot's text changes. The full catalog chose an in-place mutation and clipped the final state. [Frozen criteria](postfix/design.md) · [Reviews](postfix/reviews.csv)
- **Same snapshot with explicit immutable contents, two matched turns and one library trial.** Both contracts initially wrote custom vector programs. Both got the contents right, with lines crossing labels. Adding per-node values to the API let Luna use the computed links view, bringing the compact contract's first panel from 14.21 s to 6.93 s in this single comparison. It incorrectly showed Y before allocation. An explicit absent-node field and a local edit fixed the timeline. Live generation of the absence field is untested. [Original live figure](value-check/immutable-snapshot--luna--payload.png) · [Corrected offline figure](lifetime-replay/immutable-snapshot--luna--payload.png)
- **One saved timing-error example, two presentations.** The original figure and the equal-scale close-ups both satisfy the technical rubric. The renderer now measures both amplitude changes from the same function and labels the comparison directly. The reader accepted Close-ups only. The independent technical scores and the frozen reviewer prediction are preserved. [Original](payload/sampling-jitter--luna--payload.png) · [Close-ups](window-replay/sampling-jitter--luna--payload.png)

## Transferring the reader’s Close-ups choice

Close-ups alone cleared the reader’s bar. It retained the signal for context, tied both sites to equal-scale windows, and put the measured difference beside the comparison. The two archived technical grades remain equal. Future reviews check whether the source and consequence of a small difference can be traced through the actual marks.

On two previously unused bank prompts, each tested once per instruction variant, all four streams produced a picture and failed at the tail. The revised wording made the posterior visible in a 100-tile group but omitted the original 1,000. For Newton, the baseline supplied a tiny second step, and the revised picture placed the huge intercept outside the frame. This does not establish a general prompt improvement. [Matched reviews](calibrated/reviews.csv)

Luna selected each new computed operation on its first try. On the same probability prompt the first panel took 2.79 s versus 11.90 s with calibrated wording alone. The population view expanded 100 flags from 1,000 inspected components. On Newton the first panel took 2.87 s versus 18.51 s. The two tangents on the same function lead to steps of −0.4875 and +9.975 on one scale. The Newton stream again had invalid trailing text. [Probability PNG](cohort-transfer/bayes--luna--current.png) · [Newton PNG](tangent-transfer/newton--luna--current.png)

A cache prompt independently exposed a missing comparison. Luna supplied all four counts in 2.74 s to the first panel. The live renderer showed the 40% write share among misses and omitted the 10% share of all accesses. The revised renderer shows both, alongside the 30% write miss rate and 5% read miss rate, using the saved command. The numerical improvement is an offline replay. The editor predicted slide-ready. The reader declined the standalone slide because the gray extent and the destinations of the accesses were unclear. [Cache transfer PNG](cohort-replays/cache-misses--luna--current.png)

## Cache Hits and Misses as Destinations

The original prompt asks which accesses reach memory under a misses-only assumption, and why the write share changes. The prior white specimen was Luna’s command replayed by an improved renderer. Sol authored the surrounding experiment report. The reader found the provenance ambiguous and the zoom uninformative. Their verdict applies to the white standalone specimen. [Frozen prediction and reader feedback](cache-calibration.json)

Using the identical cache prompt, the first route attempt produced no panel. With a complete command example in the API, the next attempt drew the 185 hits and 15 misses in 3.904 s, then emitted a malformed tail. Of the 15 misses, six were writes. A locked-count Luna edit took another 1.925 s and supplied the headline and both destination labels in the candidate. These are two measured requests, with editorial review between them. [Retry](destination-example/cache-misses--luna--current.png) · [Slide shown to the reader](destination-edit/cache-misses--reviewed.png)

On a fresh bottle-inspection prompt Luna chose the two destinations and correct counts. A label exceeded the old length cap and prevented a live image. Wrapping longer selection labels yielded 18 of 30 inspected bottles versus 60 of 300 incoming bottles from the same saved command. This verifies renderer transfer offline. It leaves live robustness open. [Replayed transfer figure](destination-replay/bottle-inspection--luna--current.png)

The reader found the cache explanation clear, with one correction: green on the miss branch suggested a favorable outcome. With counts and labels fixed, a local replay applied red to this adverse outcome. A second replay used a neutral outline for bottle inspection, which has no stated positive or negative value. Both rely on saved Luna commands. [Revised cache slide](outcome-color/cache-misses--luna--current.png) · [Inspection slide](outcome-color/bottle-inspection--luna--current.png)

On one fresh observatory prompt without color instructions, Luna used a neutral destination and emitted the same valid panel twice. First drawing 3.145 s, completion 5.255 s. Its infrared share correctly changes from 60% to 37.5%. The predeclared check specifically asked for visible light (40% to 62.5%), so the color check passed and the full check did not. [Observatory figure](color-transfer/exposure-sampling--luna--current.png)

## Following a named comparison

The observatory prompt allowed either wavelength. In the matched job-routing test, Luna emphasized whichever class the prompt named on both calls. Its short-job headline nevertheless said the share rose, while the figure correctly showed a drop from 66.7% to 33.3%. The long-job headline was correct. [Test design](named-focus/design.md)

An optional computed title fixed the final short-job image on its next try, but a wrong first image still appeared at 3.036 s. The next revision computed new focal-route headlines on receipt. The long-job headline was correct at 3.319 s, though its stream ended badly. The short-job command failed length validation on a discarded draft title. Moving that check to the displayed title recovered the saved response. On one fresh short-job draw the first headline was correct at 3.101 s; later caption edits retained the correct direction, and the stream finished at 8.136 s. This change addresses the streamed headline for this panel type. [Live verification](focus-verification/jobs-short--luna--current.png) · [Offline recovery](focus-recovery/jobs-short--luna--current.png)

## Reader decision on inverse sampling

On the same untouched bank prompt, one Luna custom drawing took 12.235 s to the first image and one computed partition drawing took 3.415 s. Both finished and mapped 0.63 to C. In the custom figure the pointer crossed a label. The new operation computes interval widths and selection from the supplied weights, with room for adjacent labels and zero-weight categories. The pair for reader review uses one saved Luna response, identical revised headings and two different layouts. Both technical reviews pass. The reader decides which representation communicates the probability on sight. [Reader question and frozen prediction](sampling-calibration.json) · [Strip](sampling-strip/inverse-cdf--luna--current.png) · [Steps](sampling-steps/inverse-cdf--luna--current.png)
