Make one slide that shows what a refined plotting library and a lower effort setting change for an AI drawer's time per figure. Auto Fig asks a model to write a short drawing program for one explanatory figure. Six new prompts were each drawn once per setting.

Median seconds per figure, Claude Opus 5.5:
- Primitives only (no library), medium effort: 31 s. 6 of 6 figures.
- Earlier short core library, medium effort: 27 s. 4 of 6 figures (2 rejected by the renderer).
- Refined core library, medium effort: 26 s. 6 of 6 figures.
- Refined core library, low effort: 11 s. 6 of 6 figures, but 1 figure showed wrong evidence.

Median seconds per figure, Sol 6.2: primitives only 21 s, short core 20 s, refined core 20 s. 6 of 6 figures each.

The reader should see at a glance that the refined core fixed the rejected figures and kept Claude about 18% faster than no library, that low effort is the much larger saving (about 2.4 times faster than medium) at a risk to correctness, and that Sol's time does not depend on the library. Draw horizontal bars on one shared seconds axis, grouped by drawer, with the value at the end of each bar and the figure count beside it. Mark the low-effort bar's caveat next to it. Use few words and no paragraphs. The headline must name the subject and the lesson.
