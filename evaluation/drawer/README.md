# Improving the Drawer

The everyday drawer gets the transcript, current drawing state and a drawing contract. A separate optimizer changes the contract in experiments. Feeding historical design notes into every drawing request would measure a different intervention and increase the context on the interactive path.

| Technique | Evidence in Auto Fig |
| --- | --- |
| Group recurring failures and retain the reasons for previous edits | The frozen drawer memory has 18 problems and 29 attempts. Entries include the context, prediction and observed outcome when known. These are records of largely manual development. |
| Improve both the instructions and the plotting system | Historical experiments changed layouts, geometry computations, validation, drawing contracts and operation discovery. Several combined changes, so the effect of each component is uncertain. |
| Give the proposer and selector the same assigned memory | The new experiment supplies each role its arm’s historical record, development trace and available PNGs. The drawer only receives the selected contract. |
| Choose among runnable changes using development evidence | Sol proposes one short addition, a local check screens the output, Luna draws, then Sol can keep the parent after seeing the results. The paper also searched sets of candidates and could modify executable harness behavior. |
| Compare continuation methods on withheld tasks | Four arms separate an archived seed, an evolved contract alone, root causes and full source history. Two topics are excluded from proposal and selection. The renderer is fixed across arms, including the seed. |
| Study continual transfer and retention | A single target round starts from historical, hand-developed source artifacts. Multi-round evolution of independent source harnesses, executable edit search, transfer between drawer models, and source-retention checks remain open. |

The paper reports a mean 2.36-point advantage for improvement memory across ten paired coding continuations. Those are held-out coding scores. Auto Fig must establish its own quality and timing effects. [Yu et al., method and transfer controls](https://arxiv.org/html/2611.18856v1#S3) · [Results and repeated-run analysis](https://arxiv.org/html/2611.18856v1#S4) · [Memory update procedure](https://arxiv.org/html/2611.18856v1#A4)

## Reproduce the pilot

Run the following from the repository root. The first two commands use the existing subscription for missing cells. Completed or failed calls stay on disk when resumed. The last two commands run locally. The grading packet assigns random IDs to the original figures and hides model condition and timing from the engineering reviewer.

```sh
.venv/bin/python evaluation/drawer/study.py develop
.venv/bin/python evaluation/drawer/study.py evaluate
.venv/bin/python evaluation/drawer/grade.py prepare
# On a new study, record the engineering scores against the masked IDs.
.venv/bin/python evaluation/drawer/grade.py join
```

The published grades in the atlas are tied to the exact trial path. The published grading key binds each masked ID to the original PNG hash, or to the run record when it produced no image. The figures are independent single samples even when two arms arrive at identical final instruction bytes.

## Evidence Required to Simplify

Treat full improvement memory as the comparison standard. A cheaper method earns deployment when it meets a predeclared acceptable quality loss across independent source runs and target families, with supported savings in latency or quota. Judge high-level explanatory quality separately from mathematical errors, invalid commands and time to first panel. Keep prior accepted figures as source-retention checks. Multiple random draws from one edited contract measure output variation; different source histories are needed to measure variability in optimization itself.

Start the next round with competing edits in both wording and executable drawing behavior. Test their predicted fixes on development examples, carry selected attempts forward and measure the effect on reserved families. Include a transfer to Terra before applying a result from Luna across models. Hold slide acceptance with the human reader while the external grader is still being calibrated. [Frozen experiment protocol](protocol.md) · [Grader calibration evidence](../grader/README.md)
