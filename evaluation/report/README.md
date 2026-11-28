# Auto Fig Experiment Report

[![Progress and the slide-quality decision](progress.png)](progress.png)

[Before at full size](../human/images/T034.png) · [After at full size](../human/images/T035.png) · [Report source](authors/human-history-1.json)

<details><summary>Experiment plots and complete run atlas</summary>

Sol authored the plots through the Auto Fig drawing harness. Open a summary figure for the comparison, or use the atlas to inspect an individual attempt. Times are seconds from request start to a server-rendered panel. Each reviewed figure receives 0–2 points apiece for fidelity, visible evidence and legibility.

[Engineering findings and experiment decisions](../engineering/results.md) · [Machine-readable observations](observations.json)

## Three Ways to Draw

[![Three Ways to Draw](authors/selection-1.png)](authors/selection-1.png)

[Open PNG](authors/selection-1.png) · [Sol’s instructions, inputs and commands](authors/selection-1.json)

## Luna Development Prompt Timing

[![Luna Development Prompt Timing](authors/latency-1.png)](authors/latency-1.png)

[Open PNG](authors/latency-1.png) · [Sol’s instructions, inputs and commands](authors/latency-1.json)

## Luna Contract Comparison

[![Luna Contract Comparison](authors/comparison-1.png)](authors/comparison-1.png)

[Open PNG](authors/comparison-1.png) · [Sol’s instructions, inputs and commands](authors/comparison-1.json)

## First Marks Came Faster, but Finishes Varied

[![First Marks Came Faster, but Finishes Varied](authors/history-1.png)](authors/history-1.png)

[Open PNG](authors/history-1.png) · [Sol’s instructions, inputs and commands](authors/history-1.json)

## Run Atlas

Each keyed row links to its saved record and, when available, its exported figure. Blank timing and review fields mean unmeasured. Zero is a recorded score. Live trials, report-generation overhead and offline replays have separate groups. Earlier hand-drawn reference scenes and preference annotations have no independent model-run record.

### Earlier trials · page 1 of 3

[![Earlier trials · page 1 of 3](atlas/earlier-trials-R097.png)](atlas/earlier-trials-R097.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R097](../review/a-star-sol.json) | a-star | 6.2-sol · text | [PNG](../review/a-star-sol.png) | — |
| [R099](../review/binary-search-gpt-6-luna-text.json) | binary-search | 6-luna · revision | [PNG](../review/binary-search-gpt-6-luna-text.png) | — |
| [R091](../results/binary-search-gpt-6-luna-style.json) | binary-search | 6-luna · style | — | — |
| [R098](../review/binary-search-gpt-6-luna-style.json) | binary-search | 6-luna · style | [PNG](../review/binary-search-gpt-6-luna-style.png) | — |
| [R092](../results/binary-search-gpt-6-luna-text.json) | binary-search | 6-luna · text | — | — |
| [R093](../results/binary-search-gpt-6-sol-text.json) | binary-search | 6-sol · text | — | — |
| [R100](../review/binary-search-gpt-6-sol-text.json) | binary-search | 6-sol · text | [PNG](../review/binary-search-gpt-6-sol-text.png) | — |
| [R101](../review/four-card-code-gpt-6-luna-text.json) | four-card-code | 6-luna · revision | [PNG](../review/four-card-code-gpt-6-luna-text.png) | — |
| [R094](../results/four-card-code-gpt-6-luna-text.json) | four-card-code | 6-luna · text | — | — |
| [R102](../review/four-card-code-gpt-6-sol-text.json) | four-card-code | 6-sol · revision | [PNG](../review/four-card-code-gpt-6-sol-text.png) | — |

### Earlier trials · page 2 of 3

[![Earlier trials · page 2 of 3](atlas/earlier-trials-R103.png)](atlas/earlier-trials-R103.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R103](../review/four-card-parity-gpt-6-luna-text.json) | four-card-parity | 6-luna · revision | [PNG](../review/four-card-parity-gpt-6-luna-text.png) | — |
| [R095](../results/four-card-parity-gpt-6-luna-text.json) | four-card-parity | 6-luna · text | — | — |
| [R104](../review/octrees-gpt-6-luna-text.json) | octrees | 6-luna · revision | [PNG](../review/octrees-gpt-6-luna-text.png) | — |
| [R096](../results/octrees-gpt-6-luna-text.json) | octrees | 6-luna · text | — | — |
| [R001](../../examples/octrees/luna-refinement-trial.json) | octrees | 6-luna · text | — | — |
| [R105](../review/robot-control-luna-first.json) | robot-control | 6-luna · text | — | — |
| [R108](../review/robot-control-terra-first.json) | robot-control | 6.1-terra · text | [PNG](../review/robot-control-terra-first.png) | — |
| [R106](../review/robot-control-sol-first.json) | robot-control | 6.2-sol · text | — | — |
| [R107](../review/robot-control-sol-visual-review.json) | robot-control | 6.2-sol · visual review | — | — |
| [R003](../../examples/sequence-alignment/prompt-gpt-6-sol-text.json) | sequence-alignment | 6-sol · revision | [PNG](../../examples/sequence-alignment/prompt-gpt-6-sol-text.png) | — |

### Earlier trials · page 3 of 3

[![Earlier trials · page 3 of 3](atlas/earlier-trials-R002.png)](atlas/earlier-trials-R002.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R002](../../examples/sequence-alignment/appearance-review.json) | sequence-alignment | 6-sol · text | — | — |

### Calibrated · page 1 of 1

[![Calibrated · page 1 of 1](atlas/calibrated-R123.png)](atlas/calibrated-R123.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R123](../engineering/calibrated/bayes--luna--before-calibration.json) | bayes | luna · before-calibration | [PNG](../engineering/calibrated/bayes--luna--before-calibration.png) | Correct counts and posterior. A 40 by 25 grid at 29 drawing units per cell extends past the canvas; the legend and result cover cells. Malformed tail. |
| [R124](../engineering/calibrated/bayes--luna--current.json) | bayes | luna · current | [PNG](../engineering/calibrated/bayes--luna--current.png) | The correct ten red tiles stand together in a 100-flag array. The population denominator is absent, so the reader cannot locate those flags inside the 1,000. The bank criterion on the posterior passes. Malformed tail. |
| [R125](../engineering/calibrated/newton--luna--before-calibration.json) | newton | luna · before-calibration | [PNG](../engineering/calibrated/newton--luna--before-calibration.png) | The first intercept is correct. For x squared at 0.2 the tangent intercept is 0.1, while the drawing labels zero and supplies no large-jump example. Inset obscures the main graph. |
| [R126](../engineering/calibrated/newton--luna--current.json) | newton | luna · current | [PNG](../engineering/calibrated/newton--luna--current.png) | The large intercept is numerically correct at about 52.14, outside the displayed domain. Different functions and different heights contradict the same-height key. The tangent crosses the neighboring chart; malformed tail. |

### Offline replays · page 1 of 6

[![Offline replays · page 1 of 6](atlas/offline-replays-R038.png)](atlas/offline-replays-R038.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R038](../engineering/round2-replays/aliasing--luna--fieldguide.json) | aliasing | luna · fieldguide | [PNG](../engineering/round2-replays/aliasing--luna--fieldguide.png) | Curves render but generally disagree at the stated sample times. Dots at the origin alone conceal this. |
| [R127](../engineering/cohort-replays/bayes--luna--current.json) | bayes | luna · current | [PNG](../engineering/cohort-replays/bayes--luna--current.png) | Same saved command. Source and selected shares are now paired within each category, with selection rates computed from that category. |
| [R039](../engineering/round2-replays/bezier--luna--fieldguide.json) | bezier | luna · fieldguide | [PNG](../engineering/round2-replays/bezier--luna--fieldguide.png) | All three recursive interpolation levels use the same points and reach (3,4). Some small labels touch their marks. |
| [R136](../engineering/destination-replay/bottle-inspection--luna--current.json) | bottle-inspection | luna · current | [PNG](../engineering/destination-replay/bottle-inspection--luna--current.png) | Offline replay of unchanged raw text. Both destinations, rates and focal shares are correct. The subtitle vaguely implies a common scanner rule. |
| [R140](../engineering/outcome-color/bottle-inspection--luna--current.json) | bottle-inspection | luna · current | [PNG](../engineering/outcome-color/bottle-inspection--luna--current.png) | Unmodified saved command. The neutral inspection branch forwards 18 of the 30 inspected bottles from the plastic group. |
| [R128](../engineering/cohort-replays/cache-misses--luna--current.json) | cache-misses | luna · current | [PNG](../engineering/cohort-replays/cache-misses--luna--current.png) · Reader declined | Same saved command. Writes are 20/200 overall and 6/15 among misses. The figure also gives the 30% write miss rate versus 5% for reads. Editorially ready for reader calibration. |
| [R141](../engineering/outcome-color/cache-misses--luna--current.json) | cache-misses | luna · current | [PNG](../engineering/outcome-color/cache-misses--luna--current.png) · Reader preferred the muted-red miss branch | Verified 185 hits and 15 misses. Offline color edit. Red denotes the miss, and blue and orange still identify reads and writes. |
| [R016](../engineering/replays/cdf--luna--compact.json) | cdf | luna · compact | [PNG](../engineering/replays/cdf--luna--compact.png) | — |
| [R040](../engineering/round2-replays/condition-number--luna--fieldguide.json) | condition-number | luna · fieldguide | [PNG](../engineering/round2-replays/condition-number--luna--fieldguide.png) | The numeric 20-fold amplification is correct but the arrows use different scales and small labels collide. |
| [R041](../engineering/round2-replays/condition-number--luna--native.json) | condition-number | luna · native | [PNG](../engineering/round2-replays/condition-number--luna--native.png) | The thin ellipse is visible. The noise arrow follows its long direction despite being labeled as amplified along the weak direction. Cropped heading. |

### Offline replays · page 2 of 6

[![Offline replays · page 2 of 6](atlas/offline-replays-R042.png)](atlas/offline-replays-R042.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R042](../engineering/round2-replays/critical-path--luna--fieldguide.json) | critical-path | luna · fieldguide | — | Replay still rejected: Use labels of at most 20 characters. |
| [R169](../engineering/threshold-final/decision-stump--luna--current.json) | decision-stump | luna · current | [PNG](../engineering/threshold-final/decision-stump--luna--current.png) · Reader accepted | Actual PNG has equal inter-entry gaps of 45 px at 2400 px wide. The red ring identifies reading 4. |
| [R170](../engineering/threshold-label-width/decision-stump--luna--current.json) | decision-stump | luna · current | [PNG](../engineering/threshold-label-width/decision-stump--luna--current.png) | A longer first label exposes the mismatch between plotting and export font metrics. |
| [R171](../engineering/threshold-legend/decision-stump--luna--current.json) | decision-stump | luna · current | [PNG](../engineering/threshold-legend/decision-stump--luna--current.png) | Correct outcomes and single-branch rules. Gaps still differ in the browser because of font substitution. |
| [R172](../engineering/threshold-width-final/decision-stump--luna--current.json) | decision-stump | luna · current | [PNG](../engineering/threshold-width-final/decision-stump--luna--current.png) | With Ventilation needed and OK, the exported entry gaps are 45 and 47 px at 2400 px wide. |
| [R208](../engineering/fft-accepted-tone/fft--luna--current.json) | fft | luna · current | [PNG](../engineering/fft-accepted-tone/fft--luna--current.png) | Single-tone control. Even and odd totals add to 4 and cancel to 0. The lower caption is removed. |
| [R207](../engineering/fft-accepted/fft--luna--current.json) | fft | luna · current | [PNG](../engineering/fft-accepted/fft--luna--current.png) | One-line headline. The comparison now opens directly with the fixed samples and their phase arrows. |
| [R189](../engineering/fft-formula/fft--luna--current.json) | fft | luna · current | [PNG](../engineering/fft-formula/fft--luna--current.png) | The formula and paired weights are readable, but the viewer must infer the vector addition that determines the spectrum bars. |
| [R197](../engineering/fft-frequency-pairs/fft--luna--current.json) | fft | luna · current | [PNG](../engineering/fft-frequency-pairs/fft--luna--current.png) | Correct selected pair and contrasting E2 and T2. Subtitle is attached to the headline but the blank gap to the body is 212 px. |
| [R198](../engineering/fft-frequency-tone/fft--luna--current.json) | fft | luna · current | [PNG](../engineering/fft-frequency-tone/fft--luna--current.png) | Saved cosine reproduced paired outputs 4 and 0. Initial subtitle layout. |

### Offline replays · page 3 of 6

[![Offline replays · page 3 of 6](atlas/offline-replays-R199.png)](atlas/offline-replays-R199.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R199](../engineering/fft-frequency-transfer/fft--luna--current.json) | fft | luna · current | [PNG](../engineering/fft-frequency-transfer/fft--luna--current.png) | Identical mixed inputs; selected frequencies 2 and 6 yield conjugate outputs 1−2i and 1+2i. Initial subtitle layout. |
| [R201](../engineering/fft-pair-layout-tone/fft--luna--current.json) | fft | luna · current | [PNG](../engineering/fft-pair-layout-tone/fft--luna--current.png) | Final typography applied to the original single-tone example, retaining amplitude 4 and cancellation at 5. |
| [R200](../engineering/fft-pair-layout/fft--luna--current.json) | fft | luna · current | [PNG](../engineering/fft-pair-layout/fft--luna--current.png) | Verified title–subtitle ink gap 30 px, subtitle–body 110 px in the 2400 px PNG. Definition and full set of frequency pairs precede first calculation. |
| [R205](../engineering/fft-pair-rule-tone/fft--luna--current.json) | fft | luna · current | [PNG](../engineering/fft-pair-rule-tone/fft--luna--current.png) | The opening rule applies equally to the saved cosine; both same-input partial sums still add to 4 and cancel to 0. |
| [R204](../engineering/fft-pair-rule/fft--luna--current.json) | fft | luna · current | [PNG](../engineering/fft-pair-rule/fft--luna--current.png) · “This is overall fantastic.” The reader followed both partial sums and the sign change from the arrows. They requested a one-line headline and removal of the extra-cycles sentence above the arrows. | The pair map now immediately quantifies the four-cycle separation as half a turn per sample step; title grouping verified in the exported image. |
| [R193](../engineering/fft-shared-sums/fft--luna--current.json) | fft | luna · current | [PNG](../engineering/fft-shared-sums/fft--luna--current.png) · Reader values the subtitle and phase arrows. Requested tighter subtitle hierarchy, an immediate meaning for bin, values independent of index parity, and an explanation of why outputs 1 and 5 share sums and how 2 and 6 compare. | Both weighted groups precede their reuse. Bin results and highlighted magnitudes match. Unwrapped rotations are compared at fixed positions 2 and 1. |
| [R194](../engineering/fft-shared-tone/fft--luna--current.json) | fft | luna · current | [PNG](../engineering/fft-shared-tone/fft--luna--current.png) | Same layout on the cosine. The two half-sums equal 2; their addition and cancellation match spectrum magnitudes 4 and 0. |
| [R190](../engineering/fft-single-tone/fft--luna--current.json) | fft | luna · current | [PNG](../engineering/fft-single-tone/fft--luna--prior.png) | The cosine yields E=T=2. The aligned vectors reinforce at bin 1 and cancel at bin 5; labels also explain the mirror peak at 7. |
| [R191](../engineering/fft-sums/fft--luna--current.json) | fft | luna · current | [PNG](../engineering/fft-sums/fft--luna--prior.png) · Reader prefers this figure overall and wants to keep its title. Requested revision: name and show both smaller sums first, identify both highlighted outputs, and compare the same sample at two frequencies. | The components of the DFT, signs at every sampled index and both resultant lengths are traceable in one example. |
| [R196](authors/fft-groups-2.json) | fft-groups | 6.2-sol · attempt 2 | [PNG](authors/fft-groups-2.png) | — |

### Offline replays · page 4 of 6

[![Offline replays · page 4 of 6](atlas/offline-replays-R203.png)](atlas/offline-replays-R203.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R203](authors/fft-pairs-2.json) | fft-pairs | 6.2-sol · attempt 2 | [PNG](authors/fft-pairs-2.png) | — |
| [R206](authors/fft-pairs-3.json) | fft-pairs | 6.2-sol · attempt 3 | [PNG](authors/fft-pairs-3.png) | — |
| [R188](authors/fft-reader-review-2.json) | fft-reader-review | 6.2-sol · attempt 2 | [PNG](authors/fft-reader-review-2.png) | — |
| [R112](../engineering/lifetime-replay/immutable-snapshot--luna--payload.json) | immutable-snapshot | luna · payload | [PNG](../engineering/lifetime-replay/immutable-snapshot--luna--payload.png) | Offline editorial correction marks Y absent before allocation. The same original node layout now shows when Y is created and all three readings stay checkable. |
| [R155](../engineering/sampling-steps/inverse-cdf--luna--current.json) | inverse-cdf | luna · current | [PNG](../engineering/sampling-steps/inverse-cdf--luna--current.png) · Reader preferred Steps for tracing a draw on the number line | Same counts and draw. Shared editorial captions. Aligned names and chances plus the dotted projection identify C. |
| [R156](../engineering/sampling-strip/inverse-cdf--luna--current.json) | inverse-cdf | luna · current | [PNG](../engineering/sampling-strip/inverse-cdf--luna--current.png) | Same counts and draw. Shared editorial captions. Contiguous lengths and the pointer identify C. |
| [R148](../engineering/focus-recovery/jobs-long--luna--current.json) | jobs-long | luna · current | [PNG](../engineering/focus-recovery/jobs-long--luna--current.png) | Saved response. Correct numeric headline, original trailing error persists. |
| [R149](../engineering/focus-recovery/jobs-short--luna--current.json) | jobs-short | luna · current | [PNG](../engineering/focus-recovery/jobs-short--luna--current.png) | Saved failed response. Validation applies to the displayed headline and recovers the correct first figure. |
| [R017](../engineering/replays/lbfgs--luna--computed.json) | lbfgs | luna · computed | [PNG](../engineering/replays/lbfgs--luna--computed.png) | — |
| [R177](../engineering/mechanism-replays/lbfgs--luna--current.json) | lbfgs | luna · current | [PNG](../engineering/mechanism-replays/lbfgs--luna--current.png) | Preserved the final useful panel, including both stored pairs and opposite-order passes. Parser reports the no-change loop on the third consecutive noop. |

### Offline replays · page 5 of 6

[![Offline replays · page 5 of 6](atlas/offline-replays-R178.png)](atlas/offline-replays-R178.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R178](../engineering/mechanism-replays/lbfgs--luna--payload.json) | lbfgs | luna · payload | [PNG](../engineering/mechanism-replays/lbfgs--luna--payload.png) | Replay honors the supplied quadratic. The orange direction is slightly rotated from vertical, and the tightly packed numeric trail takes work to read. |
| [R158](../engineering/sampling-cutoffs/queue-boundary--luna--current.json) | queue-boundary | luna · current | [PNG](../engineering/sampling-cutoffs/queue-boundary--luna--current.png) | Number-line projection, both limits, and selected class agree. Offline replay. Both limits are explicit; the interior case repeats one tick. |
| [R160](../engineering/sampling-labels/queue-boundary--luna--current.json) | queue-boundary | luna · current | [PNG](../engineering/sampling-labels/queue-boundary--luna--current.png) | Number-line projection, both limits, and selected class agree. Final offline typography labels each internal cutoff once. |
| [R159](../engineering/sampling-cutoffs/queue-threshold--luna--current.json) | queue-threshold | luna · current | [PNG](../engineering/sampling-cutoffs/queue-threshold--luna--current.png) | Number-line projection, both limits, and selected class agree. Offline replay. Both limits are explicit; the interior case repeats one tick. |
| [R161](../engineering/sampling-labels/queue-threshold--luna--current.json) | queue-threshold | luna · current | [PNG](../engineering/sampling-labels/queue-threshold--luna--current.png) | Number-line projection, both limits, and selected class agree. Final offline typography labels each internal cutoff once. |
| [R120](../engineering/window-replay/sampling-jitter--luna--payload.json) | sampling-jitter | luna · payload | [PNG](../engineering/window-replay/sampling-jitter--luna--payload.png) · Reader accepted | Same original Luna commands. Equal-scale detail windows expose both measured errors and their 15.9-fold ratio. |
| [R168](authors/scale-transfer-2.json) | scale-transfer | 6.2-sol · attempt 2 | [PNG](authors/scale-transfer-2.png) | — |
| [R109](../engineering/transfer-replays/shaft-encoder--luna--payload.json) | shaft-encoder | luna · payload | [PNG](../engineering/transfer-replays/shaft-encoder--luna--payload.png) | The original two cosine expressions agree at all six 10 Hz encoder ticks. The measured residual is at floating-point roundoff. Recovered offline. |
| [R018](../engineering/replays/svd--luna--compact.json) | svd | luna · compact | [PNG](../engineering/replays/svd--luna--compact.png) | — |
| [R019](../engineering/replays/svd--terra--computed.json) | svd | terra · computed | [PNG](../engineering/replays/svd--terra--computed.png) | — |

### Offline replays · page 6 of 6

[![Offline replays · page 6 of 6](atlas/offline-replays-R043.png)](atlas/offline-replays-R043.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R043](../engineering/round2-replays/trie--luna--native.json) | trie | luna · native | — | Replay still rejected: Invalid figure panel field: 'nodes' |
| [R044](../engineering/round2-replays/trust-region--luna--native.json) | trust-region | luna · native | — | Replay still rejected: Vector calculation failed: TypeError: not a function |
| [R110](../engineering/transfer-replays/union-find--luna--shortlist.json) | union-find | luna · shortlist | [PNG](../engineering/transfer-replays/union-find--luna--shortlist.png) | The longer heading now renders. Two after-state arrows point past the root into empty space even though the caption states the correct parents. |
| [R045](../engineering/round2-replays/work-stealing--luna--fieldguide.json) | work-stealing | luna · fieldguide | [PNG](../engineering/round2-replays/work-stealing--luna--fieldguide.png) | The same five tasks make a four-slot versus three-slot schedule, visibly moving D to the idle worker. |

### Cohort-transfer · page 1 of 1

[![Cohort-transfer · page 1 of 1](atlas/cohort-transfer-R129.png)](atlas/cohort-transfer-R129.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R129](../engineering/cohort-transfer/bayes--luna--current.json) | bayes | luna · current | [PNG](../engineering/cohort-transfer/bayes--luna--current.png) | The source highlights 100 of 1,000, then expands those 100 to 10 faulty and 90 good. The proportions agree and the stream finished. |
| [R130](../engineering/cohort-transfer/cache-misses--luna--current.json) | cache-misses | luna · current | [PNG](../engineering/cohort-transfer/cache-misses--luna--current.png) | Correct six writes among fifteen misses, but the incoming bar omits the total write share of 20/200. The requested comparison cannot be read. |

### Color-transfer · page 1 of 1

[![Color-transfer · page 1 of 1](atlas/color-transfer-R139.png)](atlas/color-transfer-R139.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R139](../engineering/color-transfer/exposure-sampling--luna--current.json) | exposure-sampling | luna · current | [PNG](../engineering/color-transfer/exposure-sampling--luna--current.png) | Neutral destinations, correct complete counts. The prompt allows either wavelength. Luna highlighted the complementary infrared share (60% to 37.5%); it missed the predeclared visible-light comparison (40% to 62.5%). The same panel was emitted twice. |

### Computed-focus · page 1 of 1

[![Computed-focus · page 1 of 1](atlas/computed-focus-R144.png)](atlas/computed-focus-R144.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R144](../engineering/computed-focus/jobs-long--luna--current.json) | jobs-long | luna · current | [PNG](../engineering/computed-focus/jobs-long--luna--current.png) | Correct long-job headline; model wrote it freely. Malformed stream tail. |
| [R145](../engineering/computed-focus/jobs-short--luna--current.json) | jobs-short | luna · current | [PNG](../engineering/computed-focus/jobs-short--luna--current.png) | The first draft wrongly said rise. The model revised the same panel with the computed title placeholder; the final PNG is correct. Stream complete. |

### Confirmation · page 1 of 1

[![Confirmation · page 1 of 1](atlas/confirmation-R004.png)](atlas/confirmation-R004.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R004](../engineering/confirmation/image-handles--luna--current.json) | image-handles | luna · current | [PNG](../engineering/confirmation/image-handles--luna--current.png) | A alone moves from X to Y, while B and C retain their buffers. A fixed node ordering and styled arrows make each change checkable. |
| [R005](../engineering/confirmation/image-handles--luna--payload.json) | image-handles | luna · payload | [PNG](../engineering/confirmation/image-handles--luna--payload.png) | Both states show all three actual pointers. The right-side key explains the two edge treatments. The sole pointer change is clear. |
| [R006](../engineering/confirmation/shaft-encoder--luna--current.json) | shaft-encoder | luna · current | [PNG](../engineering/confirmation/shaft-encoder--luna--current.png) | Shows both specified frequencies over half a second with six coinciding readings and an explicit 10 Hz clock. The second panel is redundant and a malformed tail leaves the stream partial. |
| [R007](../engineering/confirmation/shaft-encoder--luna--payload.json) | shaft-encoder | luna · payload | — | The wave inputs are correct but the response declares a sampled operation and a conflicting signal kind. No panel renders. |

### Destination-edit · page 1 of 1

[![Destination-edit · page 1 of 1](atlas/destination-edit-R133.png)](atlas/destination-edit-R133.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R133](../engineering/destination-edit/cache-misses--luna--current.json) | cache-misses | luna · current | [PNG](../engineering/destination-edit/cache-misses--reviewed.png) · Pretty solid, with a color correction | Luna wording edit with all counts locked. The subject and physical destinations are explicit. Counts reconcile. The question prefix is dispensable. Reader acceptance is unknown. |

### Destination-example · page 1 of 1

[![Destination-example · page 1 of 1](atlas/destination-example-R134.png)](atlas/destination-example-R134.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R134](../engineering/destination-example/bottle-inspection--luna--current.json) | bottle-inspection | luna · current | — | Correct commands in raw output. A 39-character selection label exceeded the old limit. No live figure. |
| [R135](../engineering/destination-example/cache-misses--luna--current.json) | cache-misses | luna · current | [PNG](../engineering/destination-example/cache-misses--luna--current.png) | Correct routes, both miss rates and both shares. The title, subtitle and footer repeat the result. A valid panel preceded a malformed tail. |

### Destinations · page 1 of 1

[![Destinations · page 1 of 1](atlas/destinations-R137.png)](atlas/destinations-R137.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R137](../engineering/destinations/cache-misses--luna--current.json) | cache-misses | luna · current | — | No drawing. The header omitted the group counts. |

### Focus-compiled · page 1 of 1

[![Focus-compiled · page 1 of 1](atlas/focus-compiled-R146.png)](atlas/focus-compiled-R146.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R146](../engineering/focus-compiled/jobs-long--luna--current.json) | jobs-long | luna · current | [PNG](../engineering/focus-compiled/jobs-long--luna--current.png) | Computed first headline is correct; trailing output invalid. |
| [R147](../engineering/focus-compiled/jobs-short--luna--current.json) | jobs-short | luna · current | — | No image. Length validation rejected the model headline before it could be replaced. |

### Focus-verification · page 1 of 1

[![Focus-verification · page 1 of 1](atlas/focus-verification-R150.png)](atlas/focus-verification-R150.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R150](../engineering/focus-verification/jobs-short--luna--current.json) | jobs-short | luna · current | [PNG](../engineering/focus-verification/jobs-short--luna--current.png) | Fresh request. First numeric headline correct at 3.101 s. Later explicit caption also correct. Five commands and clean completion at 8.136 s. |

### Inverse-sampling · page 1 of 1

[![Inverse-sampling · page 1 of 1](atlas/inverse-sampling-R151.png)](atlas/inverse-sampling-R151.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R151](../engineering/inverse-sampling/inverse-cdf--luna--current.json) | inverse-cdf | luna · current | [PNG](../engineering/inverse-sampling/inverse-cdf--luna--current.png) | Correct interval widths and 0.63 in C. The pointer crosses the C label; the A label crowds its edges and the cut-point caption is close to the ticks. |

### Mechanism-examples · page 1 of 1

[![Mechanism-examples · page 1 of 1](atlas/mechanism-examples-R174.png)](atlas/mechanism-examples-R174.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R174](../engineering/mechanism-examples/fft--luna--current.json) | fft | luna · current | [PNG](../engineering/mechanism-examples/fft--luna--current.png) · The reader could not identify the Fourier sum, what the bins measure, or why reversing the odd contribution matters to the FFT. | Both contributions reach both ports. The two outputs match the full DFT; phase reversal is visible. The headline assumes familiarity with bins. |
| [R175](../engineering/mechanism-examples/lbfgs--luna--current.json) | lbfgs | luna · current | [PNG](../engineering/mechanism-examples/lbfgs--luna--current.png) | The directions visibly differ, but the final two displacements are collinear. The older pair adds no new directional evidence. Repeated revisions timed out. |

### Mechanism-networks · page 1 of 1

[![Mechanism-networks · page 1 of 1](atlas/mechanism-networks-R186.png)](atlas/mechanism-networks-R186.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R186](../engineering/mechanism-networks/graph-laplacian--luna--current.json) | graph-laplacian | luna · current | [PNG](../engineering/mechanism-networks/graph-laplacian--luna--current.png) | Model used fig.couplings. Graph and adjacency agree; warming rates +2,+1,−3 conserve total temperature. The temperatures and direction of heat flow live in separate lines of prose. |

### Mechanism-payload · page 1 of 1

[![Mechanism-payload · page 1 of 1](atlas/mechanism-payload-R176.png)](atlas/mechanism-payload-R176.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R176](../engineering/mechanism-payload/lbfgs--luna--payload.json) | lbfgs | luna · payload | [PNG](../engineering/mechanism-payload/lbfgs--luna--payload.png) | The stream finished, but the renderer drew its fallback quadratic instead of the supplied nested matrix and path. |

### Mechanism-transfer · page 1 of 1

[![Mechanism-transfer · page 1 of 1](atlas/mechanism-transfer-R179.png)](atlas/mechanism-transfer-R179.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R179](../engineering/mechanism-transfer/sparse-fill--luna--current.json) | sparse-fill | luna · current | [PNG](../engineering/mechanism-transfer/sparse-fill--luna--current.png) | The Schur update is correct, but the eliminated vertex remains in the after graph and covers the new edge. |

### Mechanism-verification · page 1 of 1

[![Mechanism-verification · page 1 of 1](atlas/mechanism-verification-R180.png)](atlas/mechanism-verification-R180.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R180](../engineering/mechanism-verification/fft--luna--current.json) | fft | luna · current | [PNG](../engineering/mechanism-verification/fft--luna--current.png) | Both paths reach both outputs. A zero odd partial and zero phase leave both outputs identical. |
| [R181](../engineering/mechanism-verification/lbfgs--luna--current.json) | lbfgs | luna · current | [PNG](../engineering/mechanism-verification/lbfgs--luna--current.png) | Saved pairs match the landscape and opposite-order traces. Small numeric labels limit reading distance. Timed out after hundreds of noops. |

### Mechanisms · page 1 of 1

[![Mechanisms · page 1 of 1](atlas/mechanisms-R182.png)](atlas/mechanisms-R182.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R182](../engineering/mechanisms/fft--luna--current.json) | fft | luna · current | [PNG](../engineering/mechanisms/fft--luna--current.png) | Printed FFT signs are correct. Cross-connections are absent, input wires miss their parity groups, and labels overlap. |
| [R183](../engineering/mechanisms/lbfgs--luna--current.json) | lbfgs | luna · current | — | — |
| [R184](../engineering/mechanisms/lbfgs--sol--current.json) | lbfgs | sol · current | [PNG](../engineering/mechanisms/lbfgs--sol--current.png) | Two ordered vector walks are numerically correct. The picture lacks a loss surface to explain the changed search direction. |

### Named-focus · page 1 of 1

[![Named-focus · page 1 of 1](atlas/named-focus-R152.png)](atlas/named-focus-R152.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R152](../engineering/named-focus/jobs-long--luna--current.json) | jobs-long | luna · current | [PNG](../engineering/named-focus/jobs-long--luna--current.png) | Long-job share and fourfold routing rate are correct. |
| [R153](../engineering/named-focus/jobs-short--luna--current.json) | jobs-short | luna · current | [PNG](../engineering/named-focus/jobs-short--luna--current.png) | Correct short-job arithmetic underneath a headline that reverses the direction. Invalid stream tail. |

### Partition-sampling · page 1 of 1

[![Partition-sampling · page 1 of 1](atlas/partition-sampling-R154.png)](atlas/partition-sampling-R154.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R154](../engineering/partition-sampling/inverse-cdf--luna--current.json) | inverse-cdf | luna · current | [PNG](../engineering/partition-sampling/inverse-cdf--luna--current.png) | Correct cumulative bands and selected sample. Group labels have their own lane. The headline blurs the distinction between a fixed draw and the chance of C over repeated draws. |

### Payload · page 1 of 1

[![Payload · page 1 of 1](atlas/payload-R008.png)](atlas/payload-R008.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R008](../engineering/payload/aliasing--luna--payload.json) | aliasing | luna · payload | [PNG](../engineering/payload/aliasing--luna--payload.png) | The two cosines and zero residual are consistent. The example asks for the sampling rate and the only way to obtain it is to infer it from the spacing. |
| [R009](../engineering/payload/copy-on-write--luna--payload.json) | copy-on-write | luna · payload | [PNG](../engineering/payload/copy-on-write--luna--payload.png) | One process redirects its mapping to a private frame. Both states preserve the other process's link to the original frame. |
| [R010](../engineering/payload/sampling-jitter--luna--payload.json) | sampling-jitter | luna · payload | [PNG](../engineering/payload/sampling-jitter--luna--payload.png) · Reader declined | Equal time offsets are applied at a zero crossing and peak. The signed error plot recomputes each observation and shows the size and sign difference. |
| [R011](../engineering/payload/union-find--luna--payload.json) | union-find | luna · payload | [PNG](../engineering/payload/union-find--luna--payload.png) | The same nodes keep their positions. Removed and added arrows identify exactly which parent pointers change. |

### Postfix · page 1 of 1

[![Postfix · page 1 of 1](atlas/postfix-R113.png)](atlas/postfix-R113.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R113](../engineering/postfix/phase-offset--luna--current.json) | phase-offset | luna · current | [PNG](../engineering/postfix/phase-offset--luna--current.png) | Both sampled series and residuals are correct. The title says four samples while the key lists and plot shows five. |
| [R114](../engineering/postfix/phase-offset--luna--payload.json) | phase-offset | luna · payload | [PNG](../engineering/postfix/phase-offset--luna--payload.png) | At all five 4 Hz ticks the sine and cosine are distinct. The markers and signed differences show it. |
| [R115](../engineering/postfix/shared-snapshot--luna--current.json) | shared-snapshot | luna · current | [PNG](../engineering/postfix/shared-snapshot--luna--current.png) | The program chooses an in-place edit before copying, an assumption the prompt leaves open. The last state runs off the drawing area. |
| [R116](../engineering/postfix/shared-snapshot--luna--payload.json) | shared-snapshot | luna · payload | [PNG](../engineering/postfix/shared-snapshot--luna--payload.png) | All three mappings are right. S keeps pointing to X. Unchanged contents cannot be established from those arrows alone; the prompt left mutation ambiguous. |

### Repeats · page 1 of 1

[![Repeats · page 1 of 1](atlas/repeats-R012.png)](atlas/repeats-R012.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R012](../engineering/repeats/cdf--luna--baseline.json) | cdf | luna · baseline | [PNG](../engineering/repeats/cdf--luna--baseline.png) | The area and CDF agree in two panels. The quarter-area annotation is small and the cutoff and formula crowd the first axis. |
| [R013](../engineering/repeats/cdf--luna--native.json) | cdf | luna · native | [PNG](../engineering/repeats/cdf--luna--native.png) | Aligned scales and the half-time mark make the area-to-height correspondence readable in one panel. |
| [R014](../engineering/repeats/svd--luna--baseline.json) | svd | luna · baseline | [PNG](../engineering/repeats/svd--luna--baseline.png) | The displayed matrix is symmetric despite the explicit request. The ellipse and displayed singular values also fail to describe that matrix. |
| [R015](../engineering/repeats/svd--luna--discovery.json) | svd | luna · discovery | [PNG](../engineering/repeats/svd--luna--discovery.png) | The first computed panel is correct. Later diagrams repeat the transformation with new colors and a generic stretch that does not carry the original basis through. The stream ended in an error. |

### Round2 · page 1 of 2

[![Round2 · page 1 of 2](atlas/round2-R020.png)](atlas/round2-R020.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R020](../engineering/round2/aliasing--luna--fieldguide.json) | aliasing | luna · fieldguide | — | Recognizable plot payload rejected because both op and kind said plot. Its two positive-frequency zero-phase sines would not match the stated samples. |
| [R021](../engineering/round2/aliasing--luna--native.json) | aliasing | luna · native | [PNG](../engineering/round2/aliasing--luna--native.png) | The 3 Hz and 5 Hz sines have opposite signs at 1/8 s. The drawn sample sequence also disagrees with those functions. |
| [R022](../engineering/round2/bezier--luna--fieldguide.json) | bezier | luna · fieldguide | — | Program asks the frame to draw a line and the canvas to draw a circle. Both convenience methods were missing. |
| [R023](../engineering/round2/bezier--luna--native.json) | bezier | luna · native | [PNG](../engineering/round2/bezier--luna--native.png) | Shared coordinates correctly interpolate through three levels to B at one third. The tiny notation and crowded central point reduce readability. Stream tail failed. |
| [R024](../engineering/round2/condition-number--luna--fieldguide.json) | condition-number | luna · fieldguide | — | A repeated vector operation name prevented the example from rendering. |
| [R025](../engineering/round2/condition-number--luna--native.json) | condition-number | luna · native | — | Raw vector arrow tag rejected before any diagram appeared. |
| [R026](../engineering/round2/critical-path--luna--fieldguide.json) | critical-path | luna · fieldguide | — | A schedule track label exceeded the renderer limit. |
| [R027](../engineering/round2/critical-path--luna--native.json) | critical-path | luna · native | [PNG](../engineering/round2/critical-path--luna--native.png) | Both copies have the same DAG. Finish times 9 and 8 agree with path durations; the far-right terminal node is clipped. |
| [R028](../engineering/round2/pipeline--luna--fieldguide.json) | pipeline | luna · fieldguide | [PNG](../engineering/round2/pipeline--luna--fieldguide.png) | Independent stages and consecutive completions are readable. The final scene omits the dependency and bubble. |
| [R029](../engineering/round2/pipeline--luna--native.json) | pipeline | luna · native | [PNG](../engineering/round2/pipeline--luna--native.png) | A custom grid clips the later completions. The second schedule contains a spurious row of clock numbers and the consumer stage sequence is incomplete. |

### Round2 · page 2 of 2

[![Round2 · page 2 of 2](atlas/round2-R030.png)](atlas/round2-R030.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R030](../engineering/round2/trie--luna--fieldguide.json) | trie | luna · fieldguide | [PNG](../engineering/round2/trie--luna--fieldguide.png) | One CA prefix branches to T and R with distinct terminal word labels. A malformed tail left the otherwise useful figure partial. |
| [R031](../engineering/round2/trie--luna--native.json) | trie | luna · native | — | Header supplied but tree node list missing. |
| [R032](../engineering/round2/trust-region--luna--fieldguide.json) | trust-region | luna · fieldguide | [PNG](../engineering/round2/trust-region--luna--fieldguide.png) | The cubic objective and quadratic agree locally and diverge on the plot. Accurate trial reductions and shrink decision are buried in the caption without markers. |
| [R033](../engineering/round2/trust-region--luna--native.json) | trust-region | luna · native | — | Vector program called a missing drawing method. |
| [R034](../engineering/round2/union-find--luna--fieldguide.json) | union-find | luna · fieldguide | [PNG](../engineering/round2/union-find--luna--fieldguide.png) | A single tree gives the original parent chain. The redirect is only described in the key. |
| [R035](../engineering/round2/union-find--luna--native.json) | union-find | luna · native | [PNG](../engineering/round2/union-find--luna--native.png) | Two states retain A through R and show rewired parent pointers. Several arcs collide with the after heading. The stream tail is invalid. |
| [R036](../engineering/round2/work-stealing--luna--fieldguide.json) | work-stealing | luna · fieldguide | — | Recognizable schedule payload rejected by duplicated component name. |
| [R037](../engineering/round2/work-stealing--luna--native.json) | work-stealing | luna · native | [PNG](../engineering/round2/work-stealing--luna--native.png) | A concrete queued task moves between workers, but worker B contains task 4 while being called idle. The state distinction is ambiguous. Stream tail failed. |

### Runs · page 1 of 4

[![Runs · page 1 of 4](atlas/runs-R046.png)](atlas/runs-R046.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R046](../engineering/runs/cdf--luna--baseline.json) | cdf | luna · baseline | [PNG](../engineering/runs/cdf--luna--baseline.png) | Quadratic CDF and quarter are correct. Density area is only described. The curve crosses a caption. |
| [R047](../engineering/runs/cdf--luna--compact.json) | cdf | luna · compact | — | Caret exponent rejected before anything rendered. |
| [R048](../engineering/runs/cdf--luna--computed.json) | cdf | luna · computed | [PNG](../engineering/runs/cdf--luna--computed.png) | Correct numbers in the text. Density exceeds the viewport and the fill covers the wrong interval. |
| [R049](../engineering/runs/cdf--luna--discovery.json) | cdf | luna · discovery | [PNG](../engineering/runs/cdf--luna--discovery.png) | Cutoff and CDF point are clear. The shaded area is under the CDF instead of the density. |
| [R050](../engineering/runs/cdf--luna--library.json) | cdf | luna · library | [PNG](../engineering/runs/cdf--luna--library.png) | The triangle reaches density one and its area is a quarter. Deadline and axis captions collide. |
| [R051](../engineering/runs/cdf--luna--native.json) | cdf | luna · native | [PNG](../engineering/runs/cdf--luna--native.png) | The same cutoff terminates the shaded triangle and marks a quarter on the adjacent curve. The total reaches one. |
| [R052](../engineering/runs/cdf--luna--witness.json) | cdf | luna · witness | [PNG](../engineering/runs/cdf--luna--witness.png) | The caption promises shading but the chart has none. The cutoff line also stops at half the correct density height. |
| [R053](../engineering/runs/cdf--terra--baseline.json) | cdf | terra · baseline | [PNG](../engineering/runs/cdf--terra--baseline.png) | Visible triangle and matched integral give the quarter. The full CDF is supplied as a formula. |
| [R054](../engineering/runs/conservation-flux--luna--computed.json) | conservation-flux | luna · computed | [PNG](../engineering/runs/conservation-flux--luna--computed.png) | The shared-face terms cancel algebraically. Both arrows point into the face and touch the mass labels, obscuring the transfer from A to B. |
| [R055](../engineering/runs/kd-tree--luna--baseline.json) | kd-tree | luna · baseline | [PNG](../engineering/runs/kd-tree--luna--baseline.png) | Map and highlighted branch show pruning and a hit. Leaf labels repeat the axis instead of identifying the points and the query caption calls a rectangle a point query. |

### Runs · page 2 of 4

[![Runs · page 2 of 4](atlas/runs-R056.png)](atlas/runs-R056.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R056](../engineering/runs/kd-tree--luna--compact.json) | kd-tree | luna · compact | [PNG](../engineering/runs/kd-tree--luna--compact.png) | Supposed horizontal and vertical split lines run diagonally from the corner. The search radius and partition cannot teach the stated rule. |
| [R057](../engineering/runs/kd-tree--luna--library.json) | kd-tree | luna · library | [PNG](../engineering/runs/kd-tree--luna--library.png) | Two highlighted points match the selected leaf. Screen Y versus “above” and the left leaf labels make the other branches misleading. |
| [R058](../engineering/runs/kd-tree--luna--witness.json) | kd-tree | luna · witness | [PNG](../engineering/runs/kd-tree--luna--witness.png) | The query crosses the root split but the tree says to prune the right. It lists C as a hit outside the search rectangle. |
| [R059](../engineering/runs/lbfgs--luna--computed.json) | lbfgs | luna · computed | — | Unresolved arrow-marker attribute. Offline recovery reveals a gradient arrow pointing in the descent direction and no computed two-loop result. |
| [R060](../engineering/runs/particle-trajectory--luna--computed.json) | particle-trajectory | luna · computed | [PNG](../engineering/runs/particle-trajectory--luna--computed.png) | Starts, goals, waypoints and bests are present. The comparison repeats identical collision drawings and the score caption has ambiguous signs. |
| [R061](../engineering/runs/pipeline--luna--baseline.json) | pipeline | luna · baseline | [PNG](../engineering/runs/pipeline--luna--baseline.png) | Stages extend beyond the canvas. The dependent timing and completion sequence are unreadable. |
| [R062](../engineering/runs/pipeline--luna--compact.json) | pipeline | luna · compact | — | Stopped while waiting on the inference stream. No PNG persisted. |
| [R063](../engineering/runs/pipeline--luna--discovery.json) | pipeline | luna · discovery | [PNG](../engineering/runs/pipeline--luna--discovery.png) | Traversal starts staggered but later completions run off the right. The dependency case is missing. |
| [R064](../engineering/runs/pipeline--luna--library.json) | pipeline | luna · library | [PNG](../engineering/runs/pipeline--luna--library.png) | Two timelines distinguish independent and dependent cases. Columns double as stage and cycle labels, with most completions absent. |
| [R065](../engineering/runs/pipeline--luna--native.json) | pipeline | luna · native | [PNG](../engineering/runs/pipeline--luna--native.png) | First schedule clips final stages. Second puts a wait and execute in the same cell and prints both. |

### Runs · page 3 of 4

[![Runs · page 3 of 4](atlas/runs-R066.png)](atlas/runs-R066.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R066](../engineering/runs/pipeline--luna--witness.json) | pipeline | luna · witness | [PNG](../engineering/runs/pipeline--luna--witness.png) | A stage-by-cycle diagonal is visible. Overlaying dependent and independent streams overwrites occupied slots and the dependency caption crosses an annotation. |
| [R067](../engineering/runs/pipeline--terra--native.json) | pipeline | terra · native | [PNG](../engineering/runs/pipeline--terra--native.png) | The final cells give consecutive completion cycles. The same stage colors reveal an empty execute slot in cycle four and a delayed consumer. |
| [R068](../engineering/runs/quantization--luna--computed.json) | quantization | luna · computed | [PNG](../engineering/runs/quantization--luna--computed.png) | The ramp, four nearest levels and the marked signed error agree. The output caption floats far from the staircase. |
| [R069](../engineering/runs/sparse-fill--luna--computed.json) | sparse-fill | luna · computed | — | Invalid JavaScript. The chosen pivot also lacks a second neighbor, so its proposed example would produce zero fill. |
| [R070](../engineering/runs/svd--luna--baseline.json) | svd | luna · baseline | [PNG](../engineering/runs/svd--luna--baseline.png) | The output ellipse has the right outline. The chosen input angle is not a principal direction and the two output rays are oblique. |
| [R071](../engineering/runs/svd--luna--compact.json) | svd | luna · compact | — | A font-family attribute prevented rendering. Its proposed matrix was also symmetric. |
| [R072](../engineering/runs/svd--luna--computed.json) | svd | luna · computed | — | Stopped while waiting on the inference stream. No PNG persisted. |
| [R073](../engineering/runs/svd--luna--discovery.json) | svd | luna · discovery | [PNG](../engineering/runs/svd--luna--discovery.png) | Four stages preserve direction identity and scale. For the shear/stretch example the displayed lengths agree with the matrix. |
| [R074](../engineering/runs/svd--luna--library.json) | svd | luna · library | [PNG](../engineering/runs/svd--luna--library.png) | Paired marks convey the mechanism. The displayed decimal singular values disagree with both the matrix and their exact radicals. |
| [R075](../engineering/runs/svd--luna--witness.json) | svd | luna · witness | [PNG](../engineering/runs/svd--luna--witness.png) | Input and output marks are linked. The decimal lengths are wrong and the right-hand vector label is clipped. |

### Runs · page 4 of 4

[![Runs · page 4 of 4](atlas/runs-R076.png)](atlas/runs-R076.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R076](../engineering/runs/svd--sol--baseline.json) | svd | sol · baseline | [PNG](../engineering/runs/svd--sol--baseline.png) | A concrete nonsymmetric matrix, right-angle marks and repeated colors carry the two directions through all four stages. |
| [R077](../engineering/runs/svd--terra--baseline.json) | svd | terra · baseline | [PNG](../engineering/runs/svd--terra--baseline.png) | The displayed vectors and singular values describe a different map. Ellipses run into neighboring stages. |
| [R078](../engineering/runs/svd--terra--computed.json) | svd | terra · computed | — | Correct matrix specification in the wrong command envelope. Offline replay later recovered it. |

### Sampling-transfer · page 1 of 1

[![Sampling-transfer · page 1 of 1](atlas/sampling-transfer-R162.png)](atlas/sampling-transfer-R162.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R162](../engineering/sampling-transfer/queue-boundary--luna--current.json) | queue-boundary | luna · current | [PNG](../engineering/sampling-transfer/queue-boundary--luna--current.png) | Correct selected class; 0.49 and 0.51 are not labeled as endpoints of the highlighted interval. |
| [R163](../engineering/sampling-transfer/queue-threshold--luna--current.json) | queue-threshold | luna · current | [PNG](../engineering/sampling-transfer/queue-threshold--luna--current.png) | The dot and footer say Interactive, but the streamed headline incorrectly says Retry. The 0.49 endpoint is absent. |

### Sampling-verification · page 1 of 1

[![Sampling-verification · page 1 of 1](atlas/sampling-verification-R164.png)](atlas/sampling-verification-R164.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R164](../engineering/sampling-verification/queue-threshold--luna--current.json) | queue-threshold | luna · current | [PNG](../engineering/sampling-verification/queue-threshold--luna--current.png) | Number-line projection, both limits, and selected class agree. Fresh first-panel headline correctly selects Interactive. |

### Scale-transfer · page 1 of 1

[![Scale-transfer · page 1 of 1](atlas/scale-transfer-R165.png)](atlas/scale-transfer-R165.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R165](../engineering/scale-transfer/decision-stump--luna--current.json) | decision-stump | luna · current | [PNG](../engineering/scale-transfer/decision-stump--luna--current.png) | Six visible readings but both 5 and 6.5 are in the same empty gap. S5 at 9 cannot change side. The text claims one error. |

### Selection · page 1 of 1

[![Selection · page 1 of 1](atlas/selection-R079.png)](atlas/selection-R079.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R079](../engineering/selection/aliasing--luna--current.json) | aliasing | luna · current | [PNG](../engineering/selection/aliasing--luna--current.png) | The key says all samples are zero. Its own lower plot shows nonzero differences. This example contradicts the central claim. |
| [R080](../engineering/selection/aliasing--luna--shortlist.json) | aliasing | luna · shortlist | [PNG](../engineering/selection/aliasing--luna--shortlist.png) | The 1 and 4 Hz cosines agree at 5 samples/s. Coincident markers and the zero residual corroborate the claim. |
| [R081](../engineering/selection/copy-on-write--luna--current.json) | copy-on-write | luna · current | [PNG](../engineering/selection/copy-on-write--luna--current.png) | Shows both shared mappings and the writer's new private frame. Lower labels collide and the stream tail failed. |
| [R082](../engineering/selection/copy-on-write--luna--shortlist.json) | copy-on-write | luna · shortlist | [PNG](../engineering/selection/copy-on-write--luna--shortlist.png) | Both mappings are correct. The first shared-frame mark obscures the after heading. |
| [R083](../engineering/selection/sampling-jitter--luna--current.json) | sampling-jitter | luna · current | [PNG](../engineering/selection/sampling-jitter--luna--current.png) | Equal time shifts produce visibly different amplitude errors near a crossing and peak. Several key annotations are small. |
| [R084](../engineering/selection/sampling-jitter--luna--shortlist.json) | sampling-jitter | luna · shortlist | [PNG](../engineering/selection/sampling-jitter--luna--shortlist.png) | The errors 0.1253 and −0.0079 agree with the evaluations at the two shifted times. Nominal and late annotations crowd the marks. |
| [R085](../engineering/selection/union-find--luna--current.json) | union-find | luna · current | [PNG](../engineering/selection/union-find--luna--current.png) | The chain and new root are named. Several after-state edges join a common line below the root and crowd the heading. |
| [R086](../engineering/selection/union-find--luna--shortlist.json) | union-find | luna · shortlist | — | An 84-character panel title exceeded the renderer limit before the first panel. |

### Snapshot-check · page 1 of 1

[![Snapshot-check · page 1 of 1](atlas/snapshot-check-R117.png)](atlas/snapshot-check-R117.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R117](../engineering/snapshot-check/immutable-snapshot--luna--current.json) | immutable-snapshot | luna · current | [PNG](../engineering/snapshot-check/immutable-snapshot--luna--current.png) | All three states give correct bindings and read values. Several edges run through other handle labels. |
| [R118](../engineering/snapshot-check/immutable-snapshot--luna--payload.json) | immutable-snapshot | luna · payload | [PNG](../engineering/snapshot-check/immutable-snapshot--luna--payload.png) | All three states and the final CAT/BAT readings can be verified. Several diagonal edges intersect node labels. |

### Tangent-transfer · page 1 of 1

[![Tangent-transfer · page 1 of 1](atlas/tangent-transfer-R131.png)](atlas/tangent-transfer-R131.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R131](../engineering/tangent-transfer/newton--luna--current.json) | newton | luna · current | [PNG](../engineering/tangent-transfer/newton--luna--current.png) | On x squared minus one, slopes 3.2 and 0.1 give the shown intercepts 1.1125 and 10.025. The full jumps fit a common axis and match the two sites. A malformed trailing response prevents a strict completion. |

### Threshold-verification · page 1 of 1

[![Threshold-verification · page 1 of 1](atlas/threshold-verification-R166.png)](atlas/threshold-verification-R166.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R166](../engineering/threshold-verification/decision-stump--luna--current.json) | decision-stump | luna · current | [PNG](../engineering/threshold-verification/decision-stump--reviewed.png) · Revision requested | Six readings stay fixed. At cutoff 5 all are correct; at cutoff 3 only the low reading 4 becomes high. Colors and shapes identify truth, the red ring locates the mistake. |

### Value-check · page 1 of 1

[![Value-check · page 1 of 1](atlas/value-check-R119.png)](atlas/value-check-R119.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R119](../engineering/value-check/immutable-snapshot--luna--payload.json) | immutable-snapshot | luna · payload | [PNG](../engineering/value-check/immutable-snapshot--luna--payload.png) | All bindings and contents after allocation are correct. The first state prematurely shows Y containing BAT. Fails fidelity. |

### Sol report generation · page 1 of 3

[![Sol report generation · page 1 of 3](atlas/Sol-report-generation-R185.png)](atlas/Sol-report-generation-R185.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R185](authors/advanced-mechanisms-1.json) | advanced-mechanisms | 6.2-sol · attempt 1 | [PNG](authors/advanced-mechanisms-1.png) | — |
| [R087](authors/atlas-1.json) | atlas | 6.2-sol · attempt 1 | [PNG](authors/atlas-1.png) | — |
| [R243](authors/blind-readers-1.json) | blind-readers | 6.2-sol · attempt 1 | [PNG](authors/blind-readers-1.png) | — |
| [R138](authors/cache-review-1.json) | cache-review | 6.2-sol · attempt 1 | [PNG](authors/cache-review-1.png) | — |
| [R132](authors/calibrated-1.json) | calibrated | 6.2-sol · attempt 1 | [PNG](authors/calibrated-1.png) | — |
| [R088](authors/comparison-1.json) | comparison | 6.2-sol · attempt 1 | [PNG](authors/comparison-1.png) | — |
| [R209](authors/fft-finish-1.json) | fft-finish | 6.2-sol · attempt 1 | [PNG](authors/fft-finish-1.png) | — |
| [R195](authors/fft-groups-1.json) | fft-groups | 6.2-sol · attempt 1 | [PNG](authors/fft-groups-1.png) | — |
| [R202](authors/fft-pairs-1.json) | fft-pairs | 6.2-sol · attempt 1 | [PNG](authors/fft-pairs-1.png) | — |
| [R187](authors/fft-reader-review-1.json) | fft-reader-review | 6.2-sol · attempt 1 | [PNG](authors/fft-reader-review-1.png) | — |

### Sol report generation · page 2 of 3

[![Sol report generation · page 2 of 3](atlas/Sol-report-generation-R192.png)](atlas/Sol-report-generation-R192.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R192](authors/fft-sum-1.json) | fft-sum | 6.2-sol · attempt 1 | [PNG](authors/fft-sum-1.png) | — |
| [R121](authors/handoff-1.json) | handoff | 6.2-sol · attempt 1 | [PNG](authors/handoff-1.png) | — |
| [R122](authors/handoff-2.json) | handoff | 6.2-sol · attempt 2 | [PNG](authors/handoff-2.png) | — |
| [R089](authors/history-1.json) | history | 6.2-sol · attempt 1 | [PNG](authors/history-1.png) | — |
| [R244](authors/human-history-1.json) | human-history | 6.2-sol · attempt 1 | [PNG](authors/human-history-1.png) | — |
| [R111](authors/latency-1.json) | latency | 6.2-sol · attempt 1 | [PNG](authors/latency-1.png) | — |
| [R142](authors/outcome-color-1.json) | outcome-color | 6.2-sol · attempt 1 | [PNG](authors/outcome-color-1.png) | — |
| [R143](authors/outcome-color-2.json) | outcome-color | 6.2-sol · attempt 2 | [PNG](authors/outcome-color-2.png) | — |
| [R157](authors/sampling-choice-1.json) | sampling-choice | 6.2-sol · attempt 1 | [PNG](authors/sampling-choice-1.png) | — |
| [R167](authors/scale-transfer-1.json) | scale-transfer | 6.2-sol · attempt 1 | — | — |

### Sol report generation · page 3 of 3

[![Sol report generation · page 3 of 3](atlas/Sol-report-generation-R090.png)](atlas/Sol-report-generation-R090.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R090](authors/selection-1.json) | selection | 6.2-sol · attempt 1 | [PNG](authors/selection-1.png) | — |
| [R173](authors/threshold-legend-1.json) | threshold-legend | 6.2-sol · attempt 1 | [PNG](authors/threshold-legend-1.png) | — |

### Historical blind readers · page 1 of 3

[![Historical blind readers · page 1 of 3](atlas/historical-blind-readers-R245.png)](atlas/historical-blind-readers-R245.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R245](../blind/historical-runs/T017--luna.json) | BVH and octree | luna · T017 | [PNG](../human/images/T017.png) | The diagram gives the claimed paths and counts, but does not fully show how the octree’s numbered-cell layout is constructed or how its entries lead to a point or split; the reader must connect the map, cell tables, and captions. The spatial drawings are top views, so the three-dimensional halving is described rather than shown. |
| [R248](../blind/historical-runs/T018--luna.json) | BVH and octree | luna · T018 | [PNG](../human/images/T018.png) | The marks show point locations and example outcomes, but do not define how boxes or cells are formed beyond the stated splits, or how arbitrary query shapes spanning multiple cells are handled. I infer the Q and G outlines represent search boxes and that the colored dots are the stored points. |
| [R246](../blind/historical-runs/T017--sol.json) | BVH and octree | sol · T017 | [PNG](../human/images/T017.png) | The top view shows Q inside cell 3’s footprint, but its containment in the lower layer is stated rather than shown in depth. The table also labels cell 1 as “split” without showing its child entries, so a reader cannot trace that subtree from the table. |
| [R249](../blind/historical-runs/T018--sol.json) | BVH and octree | sol · T018 | [PNG](../human/images/T018.png) | The cell 3 inset shows C and D separated in the top-down view, but the 3D view only labels that cell ‘split,’ so their depth placement is not shown. I had to take the printed statement that Q fits inside cell 1 as establishing depth containment; the overhead view alone cannot show that. |
| [R247](../blind/historical-runs/T017--terra.json) | BVH and octree | terra · T017 | [PNG](../human/images/T017.png) | The octree’s three-dimensional subdivision is represented by a top view and layer tables rather than a 3D cube; the reader must connect those representations. The figure demonstrates this particular query, but does not show how the octree search handles a query crossing cell boundaries. |
| [R250](../blind/historical-runs/T018--terra.json) | BVH and octree | terra · T018 | [PNG](../human/images/T018.png) | The octree panel does not show how the gap search G proceeds, so its result and test count cannot be traced there. The figure also leaves the precise rule for selecting cells intersected by a search box implicit; I inferred it from the Q example. |
| [R251](../blind/historical-runs/T034--luna.json) | Binary search | luna · T034 | [PNG](../human/images/T034.png) | The sequence and outcomes are visible, but the slide does not explain why each midpoint is chosen or prove the worst-case time claims. I inferred that the blank positions on later rows are discarded values and that the highlighted values are the ones checked. |
| [R254](../blind/historical-runs/T035--luna.json) | Binary search | luna · T035 | [PNG](../human/images/T035.png) | The rows show the shrinking candidate ranges, but do not state the exact midpoint-selection rule, and the displayed candidate counts 15 → 7 → 3 → 1 do not spell out how each row's midpoint is chosen. The linear-search bracket says “All 10 checked before 62,” while the result panel says check 11; I had to infer that 10 preceding values plus 62 make 11 checks. |
| [R252](../blind/historical-runs/T034--sol.json) | Binary search | sol · T034 | [PNG](../human/images/T034.png) | Every candidate range shown has odd length, so the reader would have to supply a rule for choosing a middle value in an even-length range; the slide also does not show what happens when the target is absent. The O(log n) and O(n) worst-case labels are stated, while the marks directly demonstrate only the check counts for this target. |
| [R255](../blind/historical-runs/T035--sol.json) | Binary search | sol · T035 | [PNG](../human/images/T035.png) | The example uses only odd-sized ranges, so it does not show how to choose a middle position in an even-sized range or what happens when the target is absent. The worst-case bounds are printed, but the reader must supply the general argument connecting the illustrated checks to those bounds. |

### Historical blind readers · page 2 of 3

[![Historical blind readers · page 2 of 3](atlas/historical-blind-readers-R253.png)](atlas/historical-blind-readers-R253.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R253](../blind/historical-runs/T034--terra.json) | Binary search | terra · T034 | [PNG](../human/images/T034.png) | The figure demonstrates one successful search, not the stated worst-case time bounds in general. I inferred that the comparison determines which side is discarded and that the candidate counts refer to the ranges before successive checks. |
| [R256](../blind/historical-runs/T035--terra.json) | Binary search | terra · T035 | [PNG](../human/images/T035.png) | The example shows which side is retained, but the general rule for choosing a middle when the candidate count is even is not stated. Understanding the worst-case complexity claims requires reasoning beyond the single 15-value example. |
| [R257](../blind/historical-runs/T037--luna.json) | Four-card color code | luna · T037 | [PNG](../human/images/T037.png) | The slide states the encoding rules but does not establish how a dealer consistently arranges cards to realize the 12 orders, or why the short-jump rule guarantees a decodable count. I had to infer how the cycle and counting instructions correspond to the four-card order; the table says the second row is “Your table” but does not show the deal process that produces it. |
| [R260](../blind/historical-runs/T038--luna.json) | Four-card color code | luna · T038 | [PNG](../human/images/T038.png) | The slide gives the 24 arrangements and illustrates that they can encode positions, but it does not fully specify the code mapping from all arrangements to positions or explain why this example's arrangement means the second candidate. I had to infer how the displayed order relates to the stated second order, and the claim that the route is within reach is supported by step counts rather than a complete demonstration for every hand. |
| [R258](../blind/historical-runs/T037--sol.json) | Four-card color code | sol · T037 | [PNG](../human/images/T037.png) | The slide shows only selected rows of one agreed pairing, so a reader can decode the displayed order but cannot reconstruct the full order-to-card mapping from the slide alone. I also had to infer why the jump starts from the later visible card in either case: once the jump’s endpoint is hidden, its starting card is later than the other remaining card of that color. |
| [R261](../blind/historical-runs/T038--sol.json) | Four-card color code | sol · T038 | [PNG](../human/images/T038.png) | The slide assigns the first two orders in the example but does not specify how to number all the other arrangements or how to order the candidate list for a three- or four-of-one-color display. A reader would have to supply those conventions to perform the trick on an arbitrary hand. |
| [R259](../blind/historical-runs/T037--terra.json) | Four-card color code | terra · T037 | [PNG](../human/images/T037.png) | The slide shows only three of the 12 agreed pairings, so the mapping for the other orders is not recoverable from the figure alone. I also had to infer how the short-jump choice relates to counting unseen cards and why the two jumps total at most 25 steps. |
| [R262](../blind/historical-runs/T038--terra.json) | Four-card color code | terra · T038 | [PNG](../human/images/T038.png) | The slide does not specify the full agreement that maps each arrangement to a message, so I had to accept the displayed arrangement’s “second order” label. It also leaves the detailed decoding procedure for the three-or-four-alike cases implicit. |
| [R263](../blind/historical-runs/T046--luna.json) | Four-card parity code | luna · T046 | [PNG](../human/images/T046.png) | The slide states that the last-three-slot order identifies one of six candidates, but does not explain the complete mapping from all six orders to candidate numbers; the example’s 3-1-2 → No. 5 link must be taken from its table. The parity rule is also compressed: the reader must infer that “opposite” means opposite rank parity and supply that 6 is even and 10 is even; the rank-value convention appears only at the bottom. |
| [R266](../blind/historical-runs/T047--luna.json) | Four-card parity code | luna · T047 | [PNG](../human/images/T047.png) | The figure states the parity rule and gives one worked example, but does not explain why the pair can be chosen to encode the hidden card or fully derive why slot 1 leaves exactly six candidates. The example also relies on interpreting the suit tie-break order and candidate slot-order table, though both are printed. |

### Historical blind readers · page 3 of 3

[![Historical blind readers · page 3 of 3](atlas/historical-blind-readers-R264.png)](atlas/historical-blind-readers-R264.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R264](../blind/historical-runs/T046--sol.json) | Four-card parity code | sol · T046 | [PNG](../human/images/T046.png) | I had to connect the parity rule to the bottom strip: an eligible rank above the first card has the same parity, while one below it has opposite parity, so wrapping across 13 ranks makes every second rank eligible. The numbered candidates are shown in ascending rank order for 6♥, but the bottom strip visits them in a different, cyclic order and the slide never explicitly states which order to use in general. |
| [R267](../blind/historical-runs/T047--sol.json) | Four-card parity code | sol · T047 | [PNG](../human/images/T047.png) | The numbered row orders candidates by ascending rank, but the bottom strip encounters them in a different order because it starts at 6♥ and wraps around; I had to infer that the strip is for counting, not indexing. The general link between the parity rule and the strip also takes a step: wrapping adds 13 to a negative rank difference, so an odd difference becomes an even forward distance. |
| [R265](../blind/historical-runs/T046--terra.json) | Four-card parity code | terra · T046 | [PNG](../human/images/T046.png) | The figure states the parity rules and shows why there are six eligible ranks, but it does not explicitly derive why those rules produce exactly that candidate set; the reader must connect the higher/lower choice to the listed parity conditions. It also does not explain why the six slot orders are assigned to candidates in the particular displayed order. |
| [R268](../blind/historical-runs/T047--terra.json) | Four-card parity code | terra · T047 | [PNG](../human/images/T047.png) | The slide illustrates the parity rule with one hand but does not demonstrate why it works for every possible same-suit pair; the reader must infer that the accomplice applies both the below/above parity rule and the displayed candidate ordering. It also does not explicitly explain why the six permutations suffice beyond listing them. |

### Blind reader replays · page 1 of 1

[![Blind reader replays · page 1 of 1](atlas/blind-reader-replays-R210.png)](atlas/blind-reader-replays-R210.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R210](../blind/recoveries/F02--sol.json) | FFT | sol · F02 | [PNG](../engineering/fft-pair-rule/fft--luna--current.png) · Reader accepted | The phase arrows show directions but not the scaled terms, so I had to translate the arrows into complex weights and do the arithmetic to check the subtotals. The footer states the \(O(N\log_2 N)\) cost, but the slide does not trace the recursive splits or count their work. |

### Blind readers · page 1 of 3

[![Blind readers · page 1 of 3](atlas/blind-readers-R217.png)](atlas/blind-readers-R217.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R217](../blind/runs/F03--luna.json) | Cache misses | luna · F03 | [PNG](../engineering/cohort-replays/cache-misses--luna--current.png) · Reader declined | The bars and labels make the counts and comparison recoverable, but the slide asserts rather than demonstrates why only misses reach memory; I rely on its bottom caption for that rule. The enlargement is schematic, not a scale-preserving depiction of the 15 accesses. |
| [R220](../blind/runs/F04--luna.json) | Cache misses | luna · F04 | [PNG](../engineering/destination-edit/cache-misses--reviewed.png) · Reader accepted | The headline's phrase “writes 40% of memory traffic” could be read as a share of all memory traffic, but the diagram’s bottom label clarifies it means writes as a share of misses reaching memory. The cache hit/miss outcomes are given as counts, not derived from an explained cache process. |
| [R218](../blind/runs/F03--sol.json) | Cache misses | sol · F03 | [PNG](../engineering/cohort-replays/cache-misses--luna--current.png) · Reader declined | I had to infer that the gray remainder of the top bar represents 185 hits and that “Selected” means misses. The slide states that only misses reach memory, but does not show how misses are determined or why the write miss rate is higher. |
| [R221](../blind/runs/F04--sol.json) | Cache misses | sol · F04 | [PNG](../engineering/destination-edit/cache-misses--reviewed.png) · Reader accepted | The slide establishes 40% by count of depicted misses, but its headline says 'memory traffic' without establishing that these misses account for all memory transactions or that traffic is measured in requests rather than bytes. The reader must connect the two miss counts to the denominator of 15, although all the numbers are shown. |
| [R219](../blind/runs/F03--terra.json) | Cache misses | terra · F03 | [PNG](../engineering/cohort-replays/cache-misses--luna--current.png) · Reader declined | The slide states that only misses reach memory but does not demonstrate why or explain what determines the different selection rates. I had to infer that the gray remainder of the top bar represents the accesses not selected as misses. |
| [R222](../blind/runs/F04--terra.json) | Cache misses | terra · F04 | [PNG](../engineering/destination-edit/cache-misses--reviewed.png) · Reader accepted | The slide treats misses as the accesses sent to memory but does not explain the underlying cache behavior or where the miss rates came from. I inferred that the different miss rates explain the increase from 10% to 40%, rather than finding that dependency stated explicitly. |
| [R211](../blind/runs/F01--luna.json) | FFT | luna · F01 | [PNG](../engineering/mechanism-examples/fft--luna--current.png) · Reader declined | The figure labels the odd transform as O but the combination uses T, without explicitly stating that they are the same contribution or how O is rotated to obtain T. It also asserts the half-turn explanation without showing the calculation connecting sample index to the displayed values. |
| [R214](../blind/runs/F02--luna.json) | FFT | luna · F02 | [PNG](../engineering/fft-pair-rule/fft--luna--current.png) · Reader accepted | The example values and arrows make the frequency-1 calculation traceable, but the slide does not show the individual complex multiplications and additions that produce E₁ and T₁, so those totals require calculation by the reader. It asserts that the same reuse repeats at every split, but illustrates only one pair and gives no full FFT computation. |
| [R212](../blind/runs/F01--sol.json) | FFT | sol · F01 | [PNG](../engineering/mechanism-examples/fft--luna--current.png) · Reader declined | The slide states the four-point results and the −45° rotation without showing the transform weights or deriving the angle, so independently checking those steps requires supplying the Fourier-transform convention and arithmetic. The circle shows opposite directions but does not label what its arrows represent. |
| [R215](../blind/runs/F02--sol.json) | FFT | sol · F02 | [PNG](../engineering/fft-pair-rule/fft--luna--current.png) · Reader accepted | Invalid \escape: line 4 column 127 (char 551) |

### Blind readers · page 2 of 3

[![Blind readers · page 2 of 3](atlas/blind-readers-R213.png)](atlas/blind-readers-R213.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R213](../blind/runs/F01--terra.json) | FFT | terra · F01 | [PNG](../engineering/mechanism-examples/fft--luna--current.png) · Reader declined | The slide does not show how the four-point transform values or the −45° rotation are calculated, or derive the half-turn-per-index claim. I had to infer that N is the sample count and supply the complex arithmetic connecting the labeled contributions to the results. |
| [R216](../blind/runs/F02--terra.json) | FFT | terra · F02 | [PNG](../engineering/fft-pair-rule/fft--luna--current.png) · Reader accepted | The reader must perform the weighted additions and allow for rounding to verify the displayed totals and magnitudes. The final complexity improvement and repeated splitting are asserted rather than worked through, so the full operation count is not demonstrated. |
| [R229](../blind/runs/F07--luna.json) | Inverse sampling | luna · F07 | [PNG](../engineering/sampling-strip/inverse-cdf--luna--current.png) | The figure gives no explicit sampling rule or endpoint convention, and does not demonstrate how the partition follows from the percentages beyond the bar widths and labels. The interval interpretation and comparison of 0.63 with the displayed boundaries are left for the reader to supply. |
| [R232](../blind/runs/F08--luna.json) | Inverse sampling | luna · F08 | [PNG](../engineering/sampling-steps/inverse-cdf--luna--current.png) | The slide illustrates one draw and states the outcome probabilities, but does not explain why assigning interval lengths equal to probabilities produces those chances. The interval boundaries and the mapping from each outcome to its interval must be inferred from the aligned bars and axis ticks. |
| [R230](../blind/runs/F07--sol.json) | Inverse sampling | sol · F07 | [PNG](../engineering/sampling-strip/inverse-cdf--luna--current.png) | The slide shows the cutoffs but leaves the reader to infer that they come from adding the probabilities in order, for example 0.1 + 0.2 = 0.3. It does not say which outcome gets a draw exactly on a cutoff, which does not affect this example. |
| [R233](../blind/runs/F08--sol.json) | Inverse sampling | sol · F08 | [PNG](../engineering/sampling-steps/inverse-cdf--luna--current.png) | The slide shows the cutoffs but leaves the reader to infer that 0.3 comes from adding 0.10 and 0.20. It does not specify which outcome gets a draw exactly at a shared cutoff, though that does not affect this example. |
| [R231](../blind/runs/F07--terra.json) | Inverse sampling | terra · F07 | [PNG](../engineering/sampling-strip/inverse-cdf--luna--current.png) | The slide does not specify which category owns a draw exactly on a boundary, though that does not affect this example. The reader must infer that the segment widths represent probabilities and that the boundaries are cumulative. |
| [R234](../blind/runs/F08--terra.json) | Inverse sampling | terra · F08 | [PNG](../engineering/sampling-steps/inverse-cdf--luna--current.png) | The slide does not state which outcome receives a draw exactly at a shared boundary such as 0.1 or 0.3. I inferred the cumulative construction from the interval lengths and tick marks rather than from an explicit rule. |
| [R223](../blind/runs/F05--luna.json) | Timing jitter | luna · F05 | [PNG](../engineering/payload/sampling-jitter--luna--payload.png) · Reader declined | The lower plot does not label which time each difference belongs to, and the plotted horizontal positions appear to be nominal times although the legend says offset +0.02; the sign convention and exact pairing must be inferred. The curve’s equation and the precise sampling rule are not given. |
| [R226](../blind/runs/F06--luna.json) | Timing jitter | luna · F06 | [PNG](../engineering/window-replay/sampling-jitter--luna--payload.png) · Reader accepted | The figure labels the shift as +0.02 s but does not spell out the calculation connecting time shift and signal slope to the reported amplitude changes. The exact curve or formula used to obtain those values is not provided, so the reader must infer the shifted-sample comparison from the markers and lower plots. |

### Blind readers · page 3 of 3

[![Blind readers · page 3 of 3](atlas/blind-readers-R224.png)](atlas/blind-readers-R224.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R224](../blind/runs/F05--sol.json) | Timing jitter | sol · F05 | [PNG](../engineering/payload/sampling-jitter--luna--payload.png) · Reader declined | The blue dots are not explicitly keyed as nominal samples, and the lower panel does not state that its stems are plotted at the nominal times. I inferred both from alignment and estimated the values from the axes because the points are not numerically labeled. |
| [R227](../blind/runs/F06--sol.json) | Timing jitter | sol · F06 | [PNG](../engineering/window-replay/sampling-jitter--luna--payload.png) · Reader accepted | The headline can sound as though the slope changes the timing error itself, but the slide holds the timing shift fixed and compares amplitude errors. The exact changes are printed rather than recoverable from the coarse main-axis ticks, and no signal equation is given to verify them independently. |
| [R225](../blind/runs/F05--terra.json) | Timing jitter | terra · F05 | [PNG](../engineering/payload/sampling-jitter--luna--payload.png) · Reader declined | The blue circles are not separately identified in the legend, so their role as nominal samples must be inferred from their pairing with the diamonds and the lower plot. Exact sample and error values are not labeled, and the signal's formula is not given. |
| [R228](../blind/runs/F06--terra.json) | Timing jitter | terra · F06 | [PNG](../engineering/window-replay/sampling-jitter--luna--payload.png) · Reader accepted | The signal equation is not printed, so the precise changes cannot be independently calculated from the plotted curve alone. I inferred the circle-to-diamond meaning by matching the upper plot to the lower panels and divided the printed change magnitudes to check the ratio. |

### Paired blind readers · page 1 of 1

[![Paired blind readers · page 1 of 1](atlas/paired-blind-readers-R237.png)](atlas/paired-blind-readers-R237.png)

| Run | Topic | Model · condition | Figure | Review |
|---|---|---|---|---|
| [R237](../blind/pairs/F03--F04.json) | Cache misses | sol · F03/F04 | [A](../engineering/cohort-replays/cache-misses--luna--current.png) · [B](../engineering/destination-edit/cache-misses--reviewed.png) | B puts the unequal miss rates on the path labeled 'sent to memory,' making it easier to see why filtering for misses raises the write share. A shows the subset to scale, but the reader must connect the 'Selected' labels back to the miss zoom. |
| [R238](../blind/pairs/F04--F03.json) | Cache misses | sol · F04/F03 | [A](../engineering/destination-edit/cache-misses--reviewed.png) · [B](../engineering/cohort-replays/cache-misses--luna--current.png) | A labels the hit and miss routes more explicitly. B makes the change in denominator visible by expanding the same highlighted subset, then shows the change in write share with aligned bars. The 30% write miss rate versus the 5% read miss rate explains why that share rises. |
| [R235](../blind/pairs/F01--F02.json) | FFT | sol · F01/F02 | [A](../engineering/mechanism-examples/fft--luna--current.png) · [B](../engineering/fft-pair-rule/fft--luna--current.png) | A makes reuse quicker to see through the branching wires. B makes the cause of the sign flip easier to discover: the bin labels, turn counts, and paired arrows let the reader compare the same sample at both bins without reconstructing the rotations from the caption. |
| [R236](../blind/pairs/F02--F01.json) | FFT | sol · F02/F01 | [A](../engineering/fft-pair-rule/fft--luna--current.png) · [B](../engineering/mechanism-examples/fft--luna--current.png) | B makes the reuse easier to trace, but A makes the cause of the sign change easier to discover: its labeled before-and-after arrows show an even weight staying put and an odd weight reversing. B's butterfly shows where to subtract, while its unlabeled phase sketch leaves more of the connection to infer. |
| [R241](../blind/pairs/F07--F08.json) | Inverse sampling | sol · F07/F08 | [A](../engineering/sampling-strip/inverse-cdf--luna--current.png) · [B](../engineering/sampling-steps/inverse-cdf--luna--current.png) | A makes the link between probability and interval length easier to see: the labeled segments visibly partition one bar, and the arrow points directly to the selected segment. B shows the same mapping, but the reader must align the scale, the staggered bars, and the row labels. |
| [R242](../blind/pairs/F08--F07.json) | Inverse sampling | sol · F08/F07 | [A](../engineering/sampling-steps/inverse-cdf--luna--current.png) · [B](../engineering/sampling-strip/inverse-cdf--luna--current.png) | Both let readers classify a new draw by finding its interval. B makes the link between chance, segment width, and selected outcome visible in one place, without matching table rows to separate bars. |
| [R239](../blind/pairs/F05--F06.json) | Timing jitter | sol · F05/F06 | [A](../engineering/payload/sampling-jitter--luna--payload.png) · [B](../engineering/window-replay/sampling-jitter--luna--payload.png) | B makes the causal comparison easier to see: equal horizontal steps produce visibly different vertical drops on a common scale. The point labels and repeated markers connect each drop to its location on the waveform without requiring the reader to match positions across plots. The reader can predict that the same small delay causes a larger amplitude error on a steeper stretch. |
| [R240](../blind/pairs/F06--F05.json) | Timing jitter | sol · F06/F05 | [A](../engineering/window-replay/sampling-jitter--luna--payload.png) · [B](../engineering/payload/sampling-jitter--luna--payload.png) | B makes it easier to predict that the same timing shift causes a larger amplitude error on a steeper part of the signal. Its aligned error marks connect each drop directly to its location on the curve. A gives more precise values, but readers must match the lettered points to separate panels. |

</details>
