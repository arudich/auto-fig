# Data-Reporting Benchmark

These ten cases test whether the drawer can make a standalone report from fixed data. The prompt and field descriptions travel with the full data. The chart used for grading lives in `references/`. Keep the reference image, evaluator checks, and reference drawing source on the grading side of the workflow.

## Second Batch

| Case | Drawing task | Grading reference |
|---|---|---|
| `census-age-pyramid` | Compare the two sides of a population pyramid and find the largest single-year cohort | [Pyramid](references/census-age-pyramid.png) · [Census Bureau slide 24](https://www.census.gov/content/dam/Census/newsroom/press-kits/2020/2020-demographic-analysis/presentation-2020-demographic-analysis-news-conference.pdf#page=24) |
| `reliability-with-censoring` | Show failures, confidence bounds, and the 500-hour removal on a survival curve | [Survival curve](references/reliability-with-censoring.png) · [NIST test and published plot](https://www.itl.nist.gov/div898/handbook/apr/section4/apr413.htm) |
| `karate-club-links` | Show which observed ties span the eventual divide and count their share | [Network](references/karate-club-links.png) · [NetworkX source and research citation](https://networkx.org/documentation/stable/reference/generated/networkx.generators.social.karate_club_graph.html) |
| `advected-square-pulse` | Compare numerical smearing and ringing against a shared exact solution | [Transport simulation](references/advected-square-pulse.png) |
| `swarm-obstacle-routes` | Trace feasible route discovery using all candidate routes and the best-so-far trajectory | [Swarm simulation](references/swarm-obstacle-routes.png) |

- Census Table 1A supplies the middle estimates for both sexes. The workbook combines ages 85 and above, so the benchmark uses ages 0–84. All 170 prepared bar endpoints agree with the published slide within 1.81 pixels after scaling the slide to 1,200 px wide.
- The NIST case uses all 11 event rows and a verified reconstruction of the published survival and confidence traces. The last failure leaves 50% estimated survival at 386 hours. At 500 hours, all ten remaining units are removed while operating. The estimate stays at 50%.
- The karate club case retains all 34 members, 78 ties and their recorded weights. There are 67 within-faction ties and 11 cross-faction ties. Force-directed coordinates are optional drawing aids.
- The transport and swarm cases are deterministic simulations. The pulse moves exactly 24 cells, and both numerical schemes conserve its mass. The swarm begins with no feasible paths and finds its first feasible path at step 3. The references and drawer use the same computed arrays.

The five first Sol responses are in [runs/batch-2](runs/batch-2/). Review Studio starts the batch at [Case 6](http://127.0.0.1:8768/review.html?room=data-census-age-pyramid). The Census draft crowds the 29 and 30 age labels, and the reliability draft clips the start of a caption. Both initial PNGs preserve those issues for review.

[Review-driven follow-up](batch-2-refinement/results.md) records the exact renderer repairs, compact recodes, reviewer calibration and fresh Sol draws for these five cases.

## First Batch

| Case | Drawing task | Grading reference |
|---|---|---|
| `penguin-bill-trends` | Compare pooled and within-species regression on the same 342 observations | [R Journal published figure](references/penguin-bill-trends.png) |
| `mauna-loa-co2` | Separate the seasonal cycle from the trend and show uncertainty across 70 months | [NOAA chart frozen on November 19, 2026](references/mauna-loa-co2.png) |
| `old-faithful-density` | Show both modes and the gap in a 75 × 75 density heatmap | [ggplot2 published heatmap](references/old-faithful-density.png) |
| `kmeans-3d-trajectory` | Follow three center paths and the objective over a 3D run | [Local Matplotlib reference](references/kmeans-3d-trajectory.png) |
| `crossing-chirps` | Align a waveform with a spectrogram and trace the two crossing bands | [Local Matplotlib reference](references/crossing-chirps.png) |

## Verify the match

- For penguins, the authors’ figure code pairs a pooled straight-line fit with three species fits, with no uncertainty bands. The data include 151 Adélie, 68 Chinstrap, and 123 Gentoo bill pairs. Only rows missing one of the two bill measurements are dropped. The printed PDF labels the chart Figure 4 and the current HTML labels it Figure 5. The cached image is a crop from PDF page 249. [Paper](https://doi.org/10.32614/RJ-2022-020) · [Authors’ figure code](https://github.com/apreshill/penguins_paper/blob/master/penguins_plots.R)
- For CO₂, both prepared series match the plotted locations of all 70 months within 0.7 px in the pinned NOAA PNG. The CSV supplies the uncertainty directly. Using the current image URL will eventually show a later date range, so use the saved PNG when grading. [NOAA chart and methods](https://gml.noaa.gov/ccgg/trends/mlo.html) · [Data citation](https://gml.noaa.gov/ccgg/trends/data.html)
- For Old Faithful, the published chart uses the package’s `faithfuld` grid directly. The prepared data contain every grid cell. The blue channel measured at each corresponding cell center in the published heatmap correlates at 0.99947 with the supplied densities. Converting density to integer units of 10⁻⁸ changes a value by at most 5 × 10⁻⁹. The two maxima are near 53 minutes waiting and 1.93 minutes erupting, and 80 minutes waiting and 4.39 minutes erupting. [Published chart and code](https://ggplot2.tidyverse.org/articles/faq-axes.html#how-can-i-remove-the-space-between-the-plot-and-the-axis) · [Dataset documentation](https://ggplot2.tidyverse.org/reference/faithfuld.html)
- The two local references plot the same frozen data arrays sent to the drawer. The k-means fixture records every assignment and center update from initialization through convergence. The spectrogram fixture includes the original sampled waveform and the precomputed power grid.
- `cases.json` records the prompt, fields, filters, units, licenses and provenance. `evidence.json` pins source, data, and reference hashes and includes the numeric grading checks. Treat derivatives in the same case as exposed development material.

## Run and review

In Review Studio, choose **Data reporting**. Every case opens with its original prompt, a zoomable reference and the first available Sol draft. **Export & next** saves the current review and opens the next case. The usual revision, reviewer and grading controls apply to every case. Revisions load the same data snapshot from disk. Exports retain the case ID, data and reference hashes, and any reviewer suggestions used in a revision.

To prepare an independent review with an automated critique, run `.venv/bin/python -m evaluation.data_reporting.seed_review CASE`. The generated chain opens with the original reference, a fresh Compact draw, Sol’s visual critique, and one revision when Sol proposes an edit. The chain keeps the case and dataset attached for any reader follow-up.

[K-means review follow-up](kmeans-followup/results.md) records the fixed-view repair, shorter drawing commands, ASD-STE100 reviewer comparison and per-plot token changes.

The first Old Faithful attempt needed support for the SVG pixel-rendering attribute. The room uses an exact renderer replay. The first 3D k-means attempt needed local sizing and label-position changes to render cleanly. Both original failures remain in `runs/initial/`, with the visible drafts in `runs/recovery/`.

The [review-driven refinement study](refinement/results.md) compares approved figures with shorter local recodes, calibrates the Sol reviewer on the archived images, and records fresh Sol draws and exact-command renderer recoveries.

```sh
.venv/bin/python -m evaluation.data_reporting.build --verify
.venv/bin/python evaluate_drawer.py --data-case penguin-bill-trends --out evaluation/data_reporting/runs
```

The first command verifies the snapshots offline. The second consumes one draw from the existing Sol subscription connection. Compact receives all plotted values and declares how to use them. At render time a vector can read `data.dataset`, while a composition can reference `dataset` in shared data. The model only has to write the drawing commands. Run records retain the prepared data hash and input bytes. To grade a draw, open its PNG and the matching reference above, then check the key pattern, quantities, units, and population or date range in `evidence.json`.

Rebuild prepared data and local references with `.venv/bin/python -m evaluation.data_reporting.build`. This reads the source snapshots locally and uses NumPy 2.0.2 and Matplotlib 3.9.4. Fetching replacements from the original moving URLs belongs to a new snapshot with its own provenance and checks.
