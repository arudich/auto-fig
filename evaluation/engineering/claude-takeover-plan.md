# Claude Takes Over Auto Fig: Plan, December 2026 – January 2027

Written for the project's reader and owner. Decided on 2 December 2026:

- **Drawer and reviewer:** Claude Opus 5.5 at medium effort draws new figures and revisions and runs the visual and headline reviews. Sol stays connected for comparisons and historical replays.
- **Goals:** a strong plotting library, a reviewer you can trust, and slide-ready first draws.
- **Your time:** about 10 figure reviews a week.
- **Budget:** the Claude Max plan's $100 of API credits each month. The credits expire monthly, and the Pro plan has none.

## Where we start

| Evidence | What it says |
|---|---|
| 17 revisions marked slide-ready | Your reference set. None came from a Sol first draw. Most came at the end of several revisions. |
| 5 paired first-draw judgments | You preferred Claude 2 times, Sol 2 times, and only the approved slide once. |
| Complaints about Claude's first drafts | Words come before the picture, or the figure is busy (4 of 5 figures). Equations or terms are undefined (2). Sections are poorly separated or white space is lopsided (2). The headline drops the subject (1). Colors or labels overlap (1). |
| Live feedback report, all reviews | Evidence for the main idea: 51 mentions in 35 reviews. Visual story and reading order: 43 in 31. Legibility and layout: 37 in 32. Purpose, symbols and context: 37 in 27. |
| Prompt bank (`evaluation/learning/splits.json`) | 60 development, 20 validation and 20 test prompts. Validation and test stay unopened until the decision weeks. |

The first-draft complaints are versions of three themes you have raised many times: story and reading order, defined symbols, and legibility. The plan treats them as one difficulty: the reader should get the idea from the picture before reading any text.

## Phases

### 1. Hand-over (week 1, 2–8 December)
- Switch Review Studio's new figures, revisions, visual review and headline check to Claude Opus 5.5 at medium effort. Keep a model picker that includes Sol.
- Record the model, effort and cost with every revision. Cache the shared drawing instructions.
- Update the default-model rules in AGENTS.md and the README.
- **Check:** the browser tests pass for each Review Studio path with Claude, plus one live draw per path. A failed draw still shows its reason at the figure.

### 2. Baseline (weeks 1–2)
- Claude makes first draws on about 20 development prompts that it has never seen, spread across subject areas. I'll also add prompts that link several ideas in one worked example.
- You judge about 10 a week in Review Studio. I sort each result as no figure, missing central evidence, harder-to-read evidence, or clear evidence. Your slide-ready label stays in its own field.
- **Output:** baseline rates and a classified complaint log, with each complaint quoted from you and tied to its revision.

### 3. Plotting library (weeks 2–5, mostly offline, almost no API spend)
- Recode 5 of your approved figures by hand to see which operations they actually needed. Candidates:
  - **Step strip:** a step rule drawn generically, as in the square-pulse slide you preferred.
  - **Sliding multiply-and-sum:** pairs each element of the window with its product and the running sum, as in the approved matched-filter slide.
  - **Framed sections with gutters,** so scenes don't float in white space.
  - **A headline slot** that names the subject.
- For each operation, compare the authored code size, the instructions needed and the rendered PNG against the hand-written version. Check label and geometry bounds mechanically.
- **Check:** the same figure uses less code and looks the same or better. Then one small live test of whether Claude finds and uses the operation.

### 4. Drawing harness (weeks 2–6)
- Turn your complaints into proposed rules. You approve each one in `evaluation/feedback/style-proposals/` before it reaches the harness. Examples:
  - Show the mechanism as marks before any equation.
  - Define every symbol on the figure, or leave it out.
  - Keep each block to a short label plus its picture.
  - Balance the space across the page.
  - The headline names the subject and the lesson.
- Add checks the renderer can do mechanically:
  - the share of the page given to text;
  - large empty regions;
  - symbols in math labels with no visible definition;
  - overlaps (an overlap check already exists).
- **Check, for every change:** the complaint it targets, the layer it changes, the visible difference expected, and a test on two unrelated kinds of figure. A failure that reaches the renderer always gets a regression test.

### 5. Reviewer (weeks 3–7)
- Claude critiques each rendered PNG against the original question in Simplified Technical English. It names the visible defects and gives a verdict.
- Seal the critic's predictions before comparing them with your held-out judgments: the archived reviews plus each week's new ones.
- **Check:** how often it agrees with your choices, measured separately for each complaint type. Only the checks where it agrees with you reliably get delegated, and only with your OK.

### 6. Validation and decision (weeks 7–8)
- Freeze the old and new harness. Draw blind pairs on validation prompts that were never used for tuning, and you judge them.
- Promote the new harness to default if it wins more pairs than it loses and introduces no new kind of failure. The test prompts stay reserved for the final decision.

## Weekly rhythm

| When | Who | What |
|---|---|---|
| Monday | Claude | Run the week's batch: at most about 60 draws, about $15. |
| Tuesday–Thursday | You | Review about 10 figures in Review Studio, in your own words. |
| Friday | Claude | Classify your notes, update the feedback report, and propose one next change. |

## Budget ($100 a month)

| Use | Share |
|---|---|
| Baseline and harness experiments | $55 |
| Reviewer calibration | $20 |
| Your everyday drawing and revisions | $15 |
| Reserve | $10 |

## What counts as progress

- **First draws:** the share of first draws you mark slide-ready, and the median number of revisions to reach slide-ready.
- **Complaints:** how often each complaint recurs per chance to observe it. A drop in mentions counts only if the problem had the same chance to appear.
- **Reviewer:** agreement with your held-out judgments, for each type of complaint.
- **Library:** authored code and instruction size for the same figure, at the same or better pixels.

## Your decisions along the way

1. Approve or edit each proposed style rule (from week 2).
2. Allow the reviewer to take over specific checks (week 7).
3. Accept the new harness as the default (week 8).

## Still unknown

- Whether medium effort is enough on hard composite figures. A small paired test at high effort will tell.
- How well a Claude critic agrees with you. That hasn't been measured yet.
- Whether library operations help Claude pick better explanations, or only shorten the code.
