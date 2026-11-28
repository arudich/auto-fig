# Can a blind reader predict a slide decision?

Eight previously reviewed PNGs cover the FFT, cache misses, timing jitter and inverse sampling. Luna, Terra and Sol each saw the same eight images separately. Each request carried only the pixels, one neutral question and the fixed reader rubric. The reader received no original prompt, file name, author, prior turns, alternate version or human verdict. Labels printed on the image were visible. These are fresh model **reviews** of archived drawings.

## Historical agreement

| Independent reader | Accepted slides recognized | Declined slides recognized | Pairs ranked in the reader's direction | Tied pairs |
| --- | ---: | ---: | ---: | ---: |
| Luna | 0/3 | 3/3 | 2/4 | 2 |
| Terra | 1/3 | 3/3 | 2/4 | 2 |
| Sol | 1/3 | 2/3 | 2/4 | 2 |

The six slide decisions cover three matched topics. Inverse sampling has only a preference label and contributes solely to the ranking. A constant “revise” verdict gets 3/6 right on this balanced sample. The absolute decision rule required 3/3 on mechanism and evidence and at least 2/3 on orientation and legibility. The ranking used the four-score total. We froze both rules and the sample in commit `55ce64a`. The same rubric reflected earlier reader feedback, so this measures retrospective agreement. The figures under each topic and the three reads of each figure are related observations.

**Prompt recovery.** All 24 independently inferred questions identify the subject on inspection. That is a coarse, analyst-coded result. The original cache task specifically asks why the write share of misses differs from its share of incoming accesses. All three inferred questions on the declined slide asked for that comparison. On the accepted slide, all three inferred questions focused on writes reaching memory and omitted the comparison. Their subsequent explanations could still recover the difference. The audit preserves the exact inferred questions and distinguishes this post-hoc coding from the frozen predictions. [Prompt audit](prompt-audit.csv) · [Original prompts, mechanism references and historical labels](calibration.json)

**Mechanism and reasons.** On the declined cache slide, Sol had to infer that gray represented 185 hits, precisely the ambiguity the reader reported. Its evidence score was nevertheless 3/3, so it approved the slide. On the accepted FFT slide all three readers described the unchanged even weights and reversed odd weights. All three then marked evidence down for the missing intermediate arithmetic. The reader could already explain the sign change from the arrows. These are two different errors a single numerical score hides. [Cache read](runs/F03--sol.json) · [FFT read](recoveries/F02--sol.json)

**A second experiment tested direct preference.** Sol received two full-resolution images in a fresh request, then saw them in reverse order in another fresh request. Each comparison asked it to trace a common operation and choose the more readable version. It chose the reader's revised FFT twice. For cache misses and jitter it chose the second image both times, changing its vote after the swap. For sampling it chose Strip twice; the reader preferred Steps for the explicit projection onto the number line. There was one draw per order. Order and ordinary sampling variation cannot be separated here. [Both-order votes and model scores](results.json)

Use an image-only read to surface what a reviewer had to infer and what it could trace. The small, curated sample gives no basis for letting any tier approve slides automatically. The next validation is prospective: save the blind predictions and their reasons on a new topic before recording a reader verdict. Keep that topic out of rubric revisions until after comparing the two.

## Reproduce or use on a new figure

From the repository root, with the project's Python environment and connected Auto Fig subscription:

```sh
.venv/bin/python evaluation/blind/review.py luna --image my-figure.png --out my-review.json
.venv/bin/python evaluation/blind/analyze.py
```

The first command makes one live review. Choose `luna`, `terra` or `sol`. Supply a new destination to preserve the result. The second recomputes the historical comparison offline. `review.py MODEL --calibration` and `pairs.py` skip recorded attempts. For this study, 24 single-image calls and eight paired calls completed inference. One Sol reply contained invalid JSON escapes around its math; its original failure remains archived, and a deterministic local parse recovered the same text and scores. Recovery is counted once in the comparison. Figure draws, reader calls and offline recovery are separately recorded in the atlas.
