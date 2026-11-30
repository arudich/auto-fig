# K-Means Review Follow-Up

The reader preferred the first figure over the critic’s edit. They identified repeated iteration labels, the direction-only inset and a prose-heavy key. Two later attempts failed the same axis-label check. The archived successful figures have clear text bounds. The two failed replies preserved their error but contain neither drawing commands nor token totals. [Source review room](http://127.0.0.1:8768/review.html?room=chain-kmeans-3d-trajectory--sol--sol--data-review&v=edit-1&compare=1)

## Proposed Figure Defaults

Use one shared explanation when the section headings, data or scale already show the relationship. An extra marker, bracket or inset earns its place when hiding it removes evidence the reader needs. Put an unfamiliar shape next to its short meaning in a distinct key. Equivalent entries can use the same treatment, and colors should retain a consistent meaning. These proposals use the reliability and transport reviews as counterexamples to blanket rules about adding text or changing fonts. They await approval as defaults. [Proposals and examples](../../feedback/style-proposals/kmeans-2026-11-29.md)

## Library

- The same fixed-view test reports two clipped axis letters with the edge repair disabled and zero with it enabled. Small inward moves keep the original pane sizes. A helper projects a complete axis key inside an allotted square.
- The matched panes can grow together by one measured caption line. The same saved k-means response that failed at the caption now renders offline. Its objective path still leaves the plot because the drawer mapped data to canvas coordinates twice.
- Reusable symbol, legend and motion helpers turn the same fixed point cloud, common-camera snapshots and inertia trace into **1,997 bytes** of drawing code. The earlier draft used 3,651 bytes and the critic’s edit used 4,501. The short rewrite passed browser checks for clipping, text overlap, text coverage and stroke interference.

[Library records](library/) · [Exact caption-failure replay](replay/) · [Compact rewrite](library/compact.png)

## Reviewer

Live visual and headline reviews use ASD-STE100 Issue 9 by default. The prompt asks for approved vocabulary and consistent terms while preserving necessary domain nouns, original quoted labels, symbols and values. Instructions use short commands and descriptive statements have a separate length limit. The checks below count sentence lengths on saved responses. Formal vocabulary and grammar conformance remains unverified. [Official ASD-STE100 Issue 9](https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf)

| Fixed Image | Earlier Style | STE-Only | Selected Reviewer |
| --- | ---: | ---: | ---: |
| K-means first draft | 8 over limit | 0 | 0 |
| K-means critic edit | 8 over limit | 1 | 0 |
| Reader-approved transport comparison | — | — | 0 |

The limits were 20 words for instruction and preservation sentences and 25 for descriptions. The STE-only reviewer was shorter but still advised enlarging the inset on the revised figure. The final reviewer identified the repeated span badges, the direction-only inset and the prose-heavy key. Its suggested edit addressed the inset and the key and left the chart brackets. The transport control was left as drawn. This study used already reviewed development examples. The reviewer remains advisory.

The initial plain-language call on the edited image and one intermediate STE call stopped early. Both are archived. The matched plain-language length result uses the completed retry. The selected version allows more output space and asks for shorter individual findings. [Exact review records](review/)

## First Draw and Token Use

Sol received the same prompt and data for each case in both arms. The older and updated guide were measured on the same compatible renderer. These are provider-reported tokens for one completed response per condition. The k-means updated value comes from its targeted retry.

| Plot | Input Tokens | Output Tokens | Total Tokens | First Panel |
| --- | ---: | ---: | ---: | ---: |
| 3D k-means | 5,050 → 5,242 | 2,598 → 2,815 | 7,648 → 8,057 (+5.3%) | 53.5 s → 58.1 s |
| Survival curve | 3,423 → 3,587 | 1,303 → 1,934 | 4,726 → 5,521 (+16.8%) | 27.0 s → 40.9 s |

The old k-means response exported with one clipped label and two label collisions. The first updated response used the four applicable helpers and failed on a caption. Its browser replay verified the caption repair and exposed the wrong coordinate conversion in the path. The targeted retry used the same helpers for the key, symbols, axis markers and motion. It rendered all three views and the inertia trace without clipping, overlap, covered text or cropped geometry. The guide now states where to use data coordinates and where to use canvas coordinates.

The survival response with the updated guide used the visual key and symbol helpers and passed the browser checks. Its earlier comparison also passed. The survival comparison predates the last k-means caption and coordinate clarification. All guide versions are in the run records.

Generated k-means drawing source fell from 2,975 to 2,535 bytes. Reasoning increased from 1,162 to 1,552 tokens. Survival drawing source increased from 2,325 to 2,752 bytes, and reasoning increased from 324 to 733 tokens. The library reduces the amount of source necessary to express a chosen layout. These live draws used more total tokens and took longer to reach a first panel. The exact increase beyond these two pairs remains unmeasured.

Two baseline runner attempts stopped before contacting the model because the timeout was started in a worker thread. Both are archived. The provider did not report usage for the updated k-means caption failure. The later runner retains streamed usage after renderer rejection where available.

[Baseline draws](draw/baseline/) · [Updated draws](draw/updated/) · [Per-Plot Measurements](report-data.json)

The final renderer also produced SVG for all 346 distinct archived vector panels in the compatibility batch. Sol drew the visual report, and two local wording corrections identified the synthetic probe and shortened the heading. All report drafts are in the run atlas. [Compatibility batch](../../engineering/kmeans-ste/renderer-batch.json)
