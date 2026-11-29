# What Five Data Reviews Improved

The five written reviews supplied the problems to fix. All human acceptance labels remain attached to the exact images the reader viewed. This is a development study on those five cases. The new draws used the original tasks and dataset bytes. The survival repeat also received the interval method and the fact that the device type was unspecified in the source.

## Rendering and Drawing Code

The original Census commands placed two age numerals in the same lane. The original survival commands clipped a caption and put a dashed guide through labels. The unchanged commands now render with distinct age labels, a wrapped caption and clearance between the guide and nearby text. Browser checks found zero clipped, covered or overlapping labels and zero stroke-label warnings in the final three exact renders and three compact recodes.

| Figure | Accepted source | Compact recode | Reduction |
| --- | ---: | ---: | ---: |
| Census pyramid | 2,408 bytes | 875 bytes | 64% |
| Survival curve | 3,592 bytes | 1,788 bytes | 50% |
| Transport pulse | 3,161 bytes | 1,699 bytes | 46% |

The hand recodes use mirrored bars on one shared scale, step curves and bands in data coordinates, and reference guides that make room for text. The reductions measure drawing source. Live usage and latency are tracked below. The renderer produced SVG for all 327 distinct archived first panels in the initial compatibility batch and all 343 in the final batch.

[Exact renders](library-v3/exact-command/) · [Compact recodes](library-v3/compact-recode/) · [Browser measurements](library-v3/library-results.json) · [Final archive replay](../../engineering/data-story-refinement/final-renderer-batch.json)

## Reviewer Agreement

| Sol reviewer | Written observations recovered | Accepted images left alone |
| --- | ---: | ---: |
| Previous instructions | 3 of 18 | Unmeasured |
| Independent checks by category | 11 of 18 | 1 of 4 |
| Independent checks with visible evidence and materiality | 14 of 18 | 2 of 4 |

The strongest candidate located the damaged event key, identified the repeated network pair list and recommended moving the incidental credit to metadata. Sol still missed the unspecified kind of test unit on the first survival figure. It also missed three editorial issues on the transport drafts involving redundant terminology, unsupported color emphasis and visual grouping. An extra trial gave those checks separate fields. It completed 11 of 12 reviews, recovered none of the four remaining observations and lost the network credit finding. Keep the earlier candidate advisory. Two recommendations on reader-approved figures show why its `revise` verdict is insufficient to reopen an accepted figure.

Each reviewer saw the exact PNG and its original task. The written human observations were withheld. All 80 live calls, including the intermediate instructions and the failed attempt, are preserved. The comparison matches reviewer findings to specific written observations and keeps them separate from the reader’s acceptance decisions.

[Frozen observations and acceptance controls](review_cases.json) · [Matched findings and remaining disagreements](review-assessment.json)

## Fresh Compact Draws

Four of five first attempts exported a PNG on the first version of the updated renderer. All three relevant cases called the new mirror or step helpers on their first try. Two additional cases supplied evidence about free-form drawings and API compatibility.

| Case | Earlier first panel | Updated first panel | Visible result |
| --- | ---: | ---: | --- |
| Census pyramid | 31.8 s | 16.5 s | Both populations and the combined cohort count were clear. Reversed input rows inverted age order. Numeric sorting fixed the unchanged command, and a fresh response used the helper at 13.1 s. |
| Survival curve | 33.7 s | 27.0 s | The event symbols and band were legible. The 29.5 s repeat labeled the pointwise interval method after it was supplied in the field notes. |
| Karate club | 43.2 s | 57.7 s | The title named the club, and the highlighted cross-faction ties and count carried the explanation without the pair list. The stroke audit still flagged paths behind labeled nodes for inspection. |
| Transport pulse | 25.9 s | 39.2 s | The opening plot showed the exact shift in cell units and the lower plots exposed spreading and ringing on shared scales. |
| Swarm routes | 45.6 s | No PNG | The first attempt and its repeat failed live on axis sizing. Compatibility with relative array indexing and compact axes allowed both original responses to render offline. The repeat also needed vertical tick-label spacing. |

The release check ran two fresh draws after reviewer selection and the final guide update. Survival rendered at 24.7 seconds. It included the device scope, pointwise interval and method, a readable event key, and an aligned removal mark. Swarm exposed a separate renderer failure when a caption needed a third line. The same response now renders using the clear space below the text box. The browser audit found no clipped, covered or overlapping labels on that replay. All three failed swarm responses recovered offline.

Two paired first panels arrived sooner and two later. The evidence supports shorter manual source and usable helper discovery. It does not establish a consistent improvement in live token use, latency or slide acceptance. The held-out question is whether the changes carry over to unfamiliar data families.

The provider reported 450,573 tokens across 80 reviewer calls, 54,583 across ten drawer calls, and 20,372 across two report-authoring calls. These are recorded usage totals. The replays and the final data update to the Sol report used local rendering.

[First draws](../runs/batch-2-refined-first/) · [Targeted repeats](../runs/batch-2-refined-repeat/) · [Release check](../runs/batch-2-refined-release/) · [Initial exact replays](../runs/batch-2-refined-exact/) · [Recovered swarm figure](../runs/batch-2-refined-caption-fit/swarm-obstacle-routes-gpt-6.2-sol-text.png) · [Code, token, timing and label audits](live-audits.json) · [Run atlas](../../report/README.md)
