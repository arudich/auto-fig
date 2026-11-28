# Reviewing the reviewers

Auto Fig's first blind readers could describe weak slides accurately. Their numerical ratings rarely detected improvements in reading order or composition. Our first direct pairwise grader also changed its mind across presentation orders.

## What we took from the paper

Yu et al. give the optimizer a history of diagnoses, individual changes, predictions, observed successes and misses, and the context in which they occurred. Their proposer and selector carry that history across settings. They isolate development feedback from held-out evaluation. In the repeated coding experiment the memory condition gained a mean 2.36 points over harness-only continuation. Independent repetitions focused on coding. This is evidence about optimizing harnesses; personal visual taste remains a separate empirical question. [Method and selection](https://arxiv.org/html/2611.18856v1#S3) · [Memory schema and update rules](https://arxiv.org/html/2611.18856v1#A4) · [Experiments and limitations](https://arxiv.org/html/2611.18856v1#S4)

Here the blind judge gets anonymous pixels and an inspection procedure. The optimizer gets prior development traces, predictions and selection decisions. The first proposal was hand-authored and frozen in commit `3fa0abb`. The follow-up proposal came from Sol. A deterministic selector can reject it, preserve its evidence and keep the previous development harness for a later round. Experiments use one comparison per order with the same two images and policy. Position effects and sampling variability remain entangled. The historical transfer families were excluded from this round's proposal and selection, but the project had seen their reader judgments before. A prospective test on later feedback is a stronger check. We have not run a controlled ablation of improvement memory itself.

## Running batches

From the root with the project Python environment:

- `evaluation/grader/batch.py --live` runs the frozen development comparison and, only after a development win, its transfer screen. It reuses the eight archived baseline calls. Reverse-order disagreement or a tie produces an abstention. Selection counts stable matches minus stable reversals and rejects any increase in reversals. The frozen rules are in [the manifest](manifest.json).
- `evaluation/grader/improve.py N --live` runs the next numbered development round. Each round reads all prior development decisions, makes at most one Sol proposal and eight judge calls, and records its reasoning, predicted fixes, observed fixes, misses and regressions. The caller chooses the number of rounds. Interrupted or failed calls stay recorded. A development selection never grants production promotion.
- `evaluation/grader/wave.py path/to/pairs.json --live` compares archived drawer outputs from a list like [the graph pilot](graph-wave/pairs.json). It runs at most two judge calls per pair, saves both readings and creates one review-room link per pair. Disagreement prioritizes a case for calibration. A stable preference stays available for sampling. Neither changes the user's grade. Use a new wave directory for changed images or a changed grader.
- `evaluation/grader/prospective.py path/to/queue.json` joins the sealed pair predictions to explicit preferences entered in the running local review rooms. It matches both image hashes and treats a blank human preference as pending.

All runs and proposal attempts have individual atlas entries. The selected drawing workspace runs locally. Its review SQLite database defaults to `.local/reviews.sqlite`, or `AUTOFIG_REVIEW_DB` can select another location. Each revision preserves its original PNG, scene, prompt and model. Each comment, rubric click and explicit preference is stored as a separate human event, including later corrections. Exporting from the room includes every image and the full event history. A new room can be registered from a saved run using `review_studio.py RUN.json --id SLUG --title TITLE` or opened from a model comparison turn.

For an archive independent of the local database, download **Export review**. Import that file with `.venv/bin/python evaluation/human/capture.py --export FILE`. The importer verifies image hashes, stores exact PNGs by content and refuses to overwrite a longer or different grade history.

Pass `--readiness` with a fresh wave directory to use the experimental standalone inspection. It asks the reviewer to trace each picture, identify an obstacle the two pictures share and grade each separately before giving a pair preference. The atlas records these as agent judgments. The heat and parent-pointer trials are in [shared obstacles](shared-obstacles/queue.json).
