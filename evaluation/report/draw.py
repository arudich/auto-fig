"""Ask Sol to author a data-bound figure using the production drawing harness."""
import argparse
import base64
import hashlib
import json
import sys
from statistics import median
import time

from records import ENG,OUT,ROOT,atlas_pages,records
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ENG))
from export_trial import export
from harness import for_turn,input_context
from pilot import deadline
from providers import stream_http
from trial import measure

MODEL='gpt-6.2-sol'
CROSS_MODEL_REPORT = """Draw a compact evidence report on whether Auto Fig's drawer and reviewer improvements transfer beyond Luna. Lead with the six-topic crossed comparison: strict passes, legibility and first panel time for Luna and Sol given the same earlier and current contracts. Give the four independent Sol validation results with readable labels. Compare the two models' recovery of the important mark in the fixed-pixel review probe. Report the development-bank coverage and how many of the 27 new Luna draws completed. Explain the common math-rendering fix and the next action briefly. Use large text, Title Case headings, generous margins, and actual data. Exact specimens are linked separately. Scope conclusions to the measured sample; no inference about model training."""
REQUESTS={
 'kmeans-ste-followup': """Make a standalone experiment figure titled 'A Clearer Key and Fewer Labels'. Use three short sections with clear margins. First show what the reader saw: redundant marks in the critic's k-means edit and a clipped axis label on later attempts. Show the fixed-view test counts and the three drawing source byte counts. Distinguish the clipped-label reproduction from the archived figures. In the reviewer section, compare the matched old and STE-only sentence-length counts, then state the final reviewer findings result and the continued advisory decision. In the last section, give two rows, one per data case, with before and after input, output, and total tokens from data.plots. Make total token changes the prominent result. Separate measured tokens from the manual source-byte savings. Use short labels and Title Case headings. No subtitle. Finish with the decision and next check in data. Leave enough width for each number and label.""",
 'data-story-refinement': """Draw one standalone visual report titled 'What Five Figure Reviews Improved'. Use three distinct sections. In 'Shorter Drawing Code', compare the accepted drawing and shorter rewrite for the Census Pyramid, Survival Curve and Transport Pulse. Use the actual byte counts and reductions. State how many local replays and recodes had clear labels. In 'Reviewer Agreement', show how many written observations Sol recovered before and after, out of 18, and how many of the four reader-approved figures Sol would leave alone. Explain that the reviewer remains advisory. In 'Fresh Sol Draws', show how many first attempts produced PNGs, how many relevant first draws used new helpers, how many failed swarm attempts recovered offline, and the timing finding. Distinguish the offline renderer recovery from live first drawings. End with the decision and the next test on unfamiliar data families. Use large type, Title Case headings, ample space, short lines, and no subtitle. The supplied numbers are the full evidence for the report.""",
 'compact-composition': """Create a standalone visual checkpoint titled 'Compact Composition Cuts Sol’s Token Use' on one line. Omit a subtitle and outer title. Lead with two matched eight-topic waves from data.comparisons. Give the blue default and teal compact figures the same median-token scale and show each paired usage reduction. Align clear live figures out of eight alongside the median tokens. Show first server panel gain and the number of timed pairs with separate labels. A short key explains the engineering grades and which timings are paired. Below that, show the image-only Sol preference from data.blind. Keep that independent visual judgment separate from the engineering counts. Below the comparisons embed the actual Sol tilted disk PNG at close to full content width, using exactly one evidenceSlots entry keyed 'Sol Draws a Tilted Disk' at the supplied aspect ratio. Label it once as a specimen from the spatial study. Below it, use three equal columns with gutters for local robustness, spatial helper use, and measurement helper use. Use data.local, data.spatial and data.measurement. Give the typed and custom measurement use on separate lines and say they were different prompt sets. Give all counts short lines of at most about 24 characters and at least 16 units tall. Skip secondary measurements if they would clutter the page. Give the decision and next test their own lines below with ample margin. No reader vote is requested.""",
 'composition-release-transfer': """Draw a concise results figure titled 'Compact and Full Sol on the Released Engine'. Use the panel headline and omit the subtitle. Give each of the eight new topics in data.cases one row. Plot its two reported token counts using blue for full Sol and teal for compact with a common horizontal scale. Alongside each pair distinguish Clear (strict), Other Figure (complete stream), and No Figure (missing), using direct words or a short key with distinct mark shapes. A missing token metric should remain visibly missing. Summarize the paired median token savings, clear figures out of eight, and the first server panel comparison. Use firstPanelDirection and firstPanelDifferenceSeconds alongside the timed-pair count, because compact can be later. Note that the two compact failures rendered when replayed with renderer fixes. Distinguish that offline result from the original performance. State data.scope and the default decision. Give every label room and read counts and times from data. Choose short Title Case headings, large type and a simple layout. No decorative geometry or repeated explanations.""",
 'first-figure-quality': """Make a compact visual audit titled "What the First Figures Lost". Use three aligned outcome bands for Full Live, Compact Live and Same Compact Commands Replayed. Each represents the same seven topics. Read all counts from data.counts and use a short visible legend distinguishing clear evidence, harder to read, missing or wrong main evidence, and no figure. Include the actual Feedback Delay examples below this comparison in evidenceSlots keyed exactly Live Output and Same Command Replayed. Put short labels above the images and give each image its supplied aspect ratio and roughly 440 of the canvas units in width. Give the reader one short cue to look for the trajectories. Briefly state the Tipping outcome and the limits and engineering decision from data. The replay used the exact same response bytes. Use large legible text and ample spacing. Omit a subtitle and decorative elements.""",
 'data-first-sol': "Make a standalone report on reducing Sol's drawing code with a shared data API. Use a short one-line Title Case headline, 'Sol Draws With One Quarter of the Tokens'. The main result is data.latest across seven unfamiliar topics from two batches. Show total-token medians and paired percentage, the estimated Standard API cost medians and savings, matched first-panel time, and separate live completion and strict-quality counts. Show the short-vector control in data.short separately. For this comparison comparable short briefs differ by access to the shared data API. Show the paired generated-token reduction and paired first-panel timing. Group original attempts separately from exact-command offline repairs in data.repaired. Distinguish 'rendered successfully' from quality. Explain the current opt-in decision and what to test before making it the default. Use short labels, generous spacing, and short arm names 'Data API' and 'Full' with room between them. Use the supplied scope and pricing note where necessary. Do not put a long subtitle below the headline. Exact specimen PNGs open separately.",
 'library-connection': "Draw a standalone experiment report about how Auto Fig will validate drawing API work quickly. Lead with the observed gap between recorded helper exposure and use, then show the new model-to-renderer path in three steps from matching request to vector views field to a shared renderer layout. Show actual data for the breadth and duration of the local SVG batch, with zero model requests for the check. Show command bytes before and after for the build graph and SVM margin. These are offline conversions of saved figures. The build graph matches the previous offline layout. The SVM margin uses the same points and boundaries with a more compact key. Identify the next open question using data.limit. Use short Title Case headings, simple marks, and ample margins. Do not imply the native form has been chosen by a live model. Omit a generic subtitle. The actual figures open separately.",
 'sol-api-reference': "Draw a concise standalone results figure about replacing Sol's full drawing reference with a shorter task-matched reference. Use the actual three paired prompts. Use aligned marks to compare time to the first server panel and mark strict first-panel quality separately, with visible text so color alone carries no outcome. Show actual helper use and completion for each arm, including zeros and failures. Show median input tokens for each arm and give the promotion decision from the data. Include the particle-filter issue in data.finding and the separate offline repair in data.repair. Scope all numerical results to these six requests. Preserve any distinction between the visual quality of a surviving PNG and stream completion. Use a short Title Case headline, no generic subtitle, short labels and generous margins. The source figures open separately.",
 'sol-linked-views': "Draw a compact standalone experiment report on a one-pass Sol default and a simpler plotting library. Lead with the actual product decision in data.default. Show first server panel time by arm for the spring and build-graph prompts, with the measured label collision named and the live helper uptake clear. Contrast this with the two local replays in data.replays. Show the raw before-and-after source-character counts and percent saved. Explain in a few words what the reusable helpers do. Use the development helper-card probe as a separate small result. Show the visual review result and the structured response smoke test. Distinguish live model quality from local code refactors. Show the current decision and next experiment. All values must come from the supplied data. Use Title Case, restrained colors and large labels, and leave plenty of room around each annotation. Use a short main headline and no auxiliary subtitle.",
 'terra-cost': "Draw a compact standalone report on the cost of getting a polished engineering figure. Use the three main paths in data.workflows (Terra Once, Terra Self-Review, Sol Once). Compare estimated API cost per attempted prompt and per polished result in cents, polished count out of four, and median total seconds. Clearly explain that cost per polished result includes the unsuccessful attempts. Make the result clear: Terra saves on the initial draft, and adding review and redraw erases the saving. Give input, output and reasoning tokens context: use meanTokens for total tokens per prompt, and point out that Terra generated fewer tokens on the first pass. Include the no-cache comparison, plus one small note that the actual requests used a ChatGPT plan and these costs are at Standard API rates. Treat the archived Sol With Luna Review result as a separate reference; its one extra polished result also qualified after an offline renderer replay. The comparison is from four matched development prompts with engineering grades, not reader approvals. End with the decision and the next experiment from the data. Use readable labels, generous margins, a short Title Case headline on one line, and a distinct visual hierarchy. Omit the Luna Self-Review row because some token counts are missing.",
 'terra-quality-time': "Show where Terra sits on the quality and latency comparison from four matched prompts. Lead with the change from Terra alone to Terra after at most one Terra review and edit. Show median first panel time, median total time, usable figures, and polished complete figures. Then put those two Terra paths beside the archived Luna alone, Luna with Luna review, and Sol alone references in data. Clearly label the references as archived, with the same tasks and engineering rubric. Use actual counts and times. Show which exact example changed meaningfully and one review stop or failure if present. Keep first visible drafts, final quality, and stream completion distinct. Use generous spacing, short Title Case headings, and large labels. Keep scope to this sample and write the recommendation succinctly. Actual specimen PNGs open separately.",
 'quality-time': "Draw a concise standalone experiment report answering which Luna and Sol workflow reaches a polished technical figure faster. Use the table fields directly from data.totals. Include six paths, their counts of usable and polished complete figures, typical total time spent, and time to polished figure where there are hits. Make it evident that some paths pass only on the visible PNG and fail the stream. Mark that medians to polished are on success cases. Show one useful reviewer instruction and whether the redraw followed it, and the earlier Sol Jacobian replay as a separate renderer control. Explain the recommendation in data. Small sample of four paired development tasks, one edit maximum. Timing counts serialized request and server render times. Use Title Case, generous spacing, and large readable words. Reserve a distinct footer line for each finding. Actual figures are linked separately. No extrapolated times or human-acceptance claim.",
 'first-figure': "Create a compact report about getting the first usable figure on screen. Lead with the decision and show the two Luna contracts across eight matched development prompts. Clearly distinguish first figures passing engineering inspection, completed streams, partial streams, missing figures and provider declines. Report the paired first-panel latency only for the shared rendered subset. Show the deterministic software outcomes separately: the browser accepts server-supported panel kinds and keeps an accepted figure after a broken tail, the parser exits early in the checked old streams, and two exact responses now render offline with the rectangle helper. Keep the report readable and brief with a short Title Case headline and large labels. The linked actual figures open separately. End with a concrete next test. Do not equate a complete stream with a slide-ready figure.",
 'state-batches': "Make a compact visual evidence report on speeding up Auto Fig experiments. Lead with the collection time and the sum of request times for the same six Luna draws, clearly labeled so the sum is not a separate serial measurement. Give the six outcomes across the three named tasks in an intelligible matrix with first panel timing. Show that the optional structured command had zero uptake. Distinguish the data-only diagnostic: both requests returned payloads quickly, neither rendered live, one rendered with header wrapping in an exact offline replay, one had invalid data. End with the candidate's status and the next general experiment. Use a short Title Case headline, margin and readable body labels. Avoid long prose, tiny text and claims of a quality improvement. The actual PNGs open separately.",
 'approved-image': "Create a compact visual handoff for an Auto Fig experiment. The goal is to see whether an approved picture helps Luna explain unfamiliar mechanisms. Show measured first-panel seconds and clipped text labels with and without the image, keyed by the two named topics. Keep the arithmetic and stream defects legible in short separate notes. State that each condition completed one of two streams. State the decision to keep the image experimental, and the next specific reader choice between two same-data Bloom-filter layouts. Give each choice a clear name and describe the reader question in plain language. The actual candidate figures open separately. Use a clear hierarchy, Title Case, few words and generous margins. Do not infer a general quality result from two topics.",
 'worked-use': "Create a compact experiment handoff for Auto Fig's owner. Use the actual data. Put the reader question at the top, with the choice between the construction and construction plus clearance. Tell the reader exactly what the choice will decide, and that the two images open separately in Review Studio. Below that show four matched Luna attempts on two development topics. Mark each as finished or partial; write a terse result about whether a practical operation was shown. Explain that the lock-in annotation's correct mean was 0.05 and drawn line corresponds to around 0.096. Show the approved QR example as the motivation, with four 3/3 ratings and a saved partial stream. The clearance panel is a checked local replay, separate from the four drawer runs. Do not draw substitutes for the linked figures. Leave generous vertical spacing. Use Title Case and small quantities of text.",
 'qr-factor-roles': 'Make a compact visual checkpoint on preventing overlapping figure labels. The main comparison is the actual browser measurements in data.cases. Show the measured number of overlapping text pairs and clipped labels, using zero when there were none. QR and integrator windup are different topics. Use plain Title Case labels and very short lines. Keep vector text well within each column with generous vertical spacing. Include one short explanation of when a colliding panel is stopped. Lead the handoff with the reader decision in data.questionForReader and its consequence. The figures themselves are linked in the chat, so omit paths, identifiers and thumbnails. The reviewed output with overlap was a partial Luna revision; two other attempts were rejected by the provider. Treat these as separate outcomes. The edited QR illustration uses geometry to show why A equals Q times R.',
 'reader-question': "Make a compact checkpoint for the owner of Auto Fig. Use three clearly separated parts. First, show the visual reviewer result on two checked images: a direct reader question elicited the correct new sampling result (B at 0.25), but the focused review got C's changed parent wrong in path halving. Generic review correctly traced the full paths but omitted the explicit second replacement. Explain that data verifies the parent link. Second, say that the original QR received Needs revision and the local revision explains A, Q and R before its worked example, with the exact two PNGs in the linked review room. Third, show exactly the user decision and how it changes our calibration. Do not embed images. Keep statements short, legible, and phrased plainly. Use only supplied data. Do not characterize the revised QR as user approved or assign an overall grader win from these two figures.",
 'claim-evidence': "Generate a restrained research checkpoint. The reader just marked QR Needs Revision, matching the saved forecast. They did not supply a diagnosis. Show the main measured result as a two-column or paired comparison naming all four images. The numbers are named targets (2/4 in each arm), not slide acceptance. Show the SVD example quantitatively: the flawed sketch's input is 90 degrees and output about 61 degrees, while the computed control's output is 90 degrees. Both reviewers wrongly challenged the computed control, and the trace reviewer also blamed the valid sketch inputs. The two arms both missed the absent B-to-display state. Show the decision and the next test from data. Avoid long paragraphs and any user question. No screenshots are supplied. Respect Title Case, simple labels and generous margins. Keep to one compact panel.",
 'explanation-brief': 'Draw a short editorial research decision figure for the project owner. Show clean, partial and missing outputs on the same two development prompts, then separate the conditional projection prototype on QR and gravity (different sample). Show how the two QR component lengths change, or how a single gravity angle cannot demonstrate a comparison. Give the next research choice. Use three legible groups. No claims of reader acceptance or measured speed advantages across unmatched tasks. Candidates are linked outside the figure.',
 'direction-audit': """Design a concise one-decision handoff. The reader wants to see how L-BFGS history turns the next search step. Show the two actual lower-panel crops stacked with generous width at their supplied aspect ratios in evidenceSlots keyed One Landscape and One per Stage. Label the first Revision 1 (both arrows share a landscape), the second Revision 2 (one landscape per stage). Do not draw substitutes. The upper calculation is identical. Make it immediately clear what the viewer is deciding and how to answer. Give just one compact line for the correctness check and one for the judge switching votes in reversed order. State what the human preference changes. Use the plate's outer headline once.""",
 'structural-review': """Create a compact reader-facing figure about whether a reviewer helps a drawer rethink a picture. Compare three matched pulse revisions in three rows: Luna advice to Luna, identical Luna advice to Sol, and Sol advice to Luna. First two changed only the subtitle; the third revised three existing body headings, ended partial and finished on offline replay. Never imply it changed geometry. Briefly show three L-BFGS draws yielded no image although the critic proposed tracing stored pairs into the search direction. Human acceptance applies only to the separate historical Sol figure. Close with the decision and next test. No embedded screenshots; candidates open separately. Keep labels readable.""",
 'repeat-repair': """Create a compact visual engineering checkpoint about catching a recurring title complaint. Show the rejected headline and the replacement as two prominent, readable lines. Compare correct headline decisions for generic and lesson-aware Luna reviewers on six selected cases. Label as a small calibration. Show what the export revealed about lost revision requests and what readers will now see when generation fails or stops early. Show the recurrence count and next test. Use the data supplied. Avoid small print and decorative cards. The corrected full figure is linked separately.""",
 'pulse-review': """Make a spare, legible checkpoint for the person who just graded two matched-filter figures. Lead with their actual decision: preferred Revision 2, both need revision, evidence 1/3 in both. One small side-by-side comparison should show how often Luna recognized the two rejected and two accepted slides, for the ordinary reading vs tracing an inference first. Use the supplied data. There were four historical images, not four independent topics. The new figure is a LOCAL LIBRARY REPLAY with the identical input, weights and all 86 scores. It is not a live Luna revision. Devote most of the report to the actual new PNG in one large evidenceSlots window keyed "Revised Figure". End with one question: do the signed bars make it clear why sample 54 wins? Reader can mark slide-ready or needs revision. Keep it readable without following this conversation. The library also worked for a three-minute moving average after an offline parser repair. Small text is unnecessary. Do not reproduce the image with code or claim that the reader has approved the replay.""",
 'bank-learning': """Design a concise experiment handoff for the owner of Auto Fig. The goal is for a cheap model to teach unfamiliar ideas on its first attempt and for a critic to recognize a good explanation. Make the main result that completing a drawing and explaining it well are different measurements. Show the Luna drawer comparison on four topics (2 development and 2 validation), as completed PNGs out of four for the existing API and freeform sheet. Mention why we kept the existing default: clearer pulse peak but lost worked multiplication, and overlapping labels. Separately, the reviewer tried three readings of five historical slides. Zero of three known opening problems exactly identified under every instruction. Asking it to reconstruct removed both flags on the two accepted controls, but it called everything clear. Keep critics advisory. The overall bank now has 32/100 exact prompts attempted; don't imply any approval count. Lower half: show both ACTUAL candidate pictures, large and side by side; use exactly two evidenceSlots, keyed Revision 1 and Revision 2 from data.examples. Give the single fast question from data.readerQuestion and indicate a preference will calibrate the critic on the identical pair. Group and title each part clearly. Target height about 1050. Use concise active language and generous margins; no extra decorative text. The compositor adds the headline. Do not predict the user's vote.""",
 'reader-friction': """Design a concise visual audit of how Auto Fig learns from recurring complaints. Use a simple quantitative chart of the most common difficulties by DISTINCT REVIEW UNITS, identifying visual story as the reader's explicit priority. Name the unit and distinguish recurrence within a review from counts of reviews. Then show the interventions and their measured outcomes, with the different denominators labeled: short new instruction vs baseline, fixed-image critic, and uptake of the state-layout API. Use only facts in data. Include the positive FFT finding and its limit if space allows. Lead with what was learned about improving the two harnesses. Finish with the practical decision and next experiment. All figure titles are short Title Case. Use an elegant composition and short phrasing: wide uncluttered quantitative marks and directly labeled outcomes; prefer stacked full-width rows to crowded columns. Explicitly wrap longer text in reserved space. Display at laptop width. Do not ask for human grades. No fabricated metrics or conclusions about a falling complaint rate.""",
 'harness-transfer': """Make a concise standalone project handoff about making improvements transfer to unfamiliar figures. Lead with the enduring product decisions: what now governs drawer behavior, reviewer behavior and machine-checkable rendering. Then show the measured baseline/candidate drawer outcomes for each named prompt, distinguishing an incomplete stream with a surviving image from no figure. Briefly use the fixed-image reviewer evidence to explain how a critique can be more accurate. Close with the rollout decision and the next independent test. The cases are evidence, not figure redesign assignments. Use large type, lean wording, an easily scanned layout and a clearly visible decision; keep the entire figure legible at laptop width. No invented quality scores and no request for a slide grade.""",
 'lbfgs-reader-review': """Create a standalone editorial figure listing five priorities from one reader's L-BFGS review and the proposed response to each. This is a readback for agreement before implementing changes. Use the information in data.items and distinguish the reader's experience from our proposed action with clear column headings. Preserve the difference between the mathematical insight (what a stored step teaches) and the visual structure (keeping the same landscape in view). Use short active phrases, warm dark ink, aligned readable type, generous margins and a single uncluttered reading order. Use a spare diagram or small marks only where they shorten the route to understanding. Make the main takeaway immediately legible: show how remembered steps change where to search next. Put the actual disagreement between reader and grader in a compact evidence line, with the same two edits unambiguously identified. End with the one proposed test. No grades to fill out, invented quotes or model rankings. Give each row enough height and wrap text explicitly into short lines. No evidence slots. No text beyond the canvas. Aim for a polished vertical page readable at normal browser width.""",
 'critic-chains': """Create a concise visual experiment report about whether a drawer can improve its own draft with an independent critic. The reader wants actual successive drawings. Show the three supplied L-BFGS images in order with three generous distinct evidenceSlots keyed Draft, Edit 1, Edit 2. Never draw substitutes for the images. Below or above them give a very compact outcome matrix for the two prompts and four drawer/critic settings. Clearly label which model draws first and which critiques. Outcomes are Sol's masked endpoint choice, unchanged pixels or missing edit. Also show the separate order-reversed Terra comparison of the two edits and the next reader decision in data.readerQuestion. If judging orders split, say so. Explain that these small paired trials do not establish a model ranking. Use short labels, a generous 1000-unit canvas and sufficient height. No prose paragraphs or invented ratings.""",
 'revision-scope': """Make a compact project handoff about the heat review. Visually distinguish the two comparisons: within-group and between-group gaps over time on one network; versus the between-group gap on one-bridge and three-bridge networks. Use a minimal schematic with matched labels so the changed question is visible. No invented curves or measurements. Show the reader's accepted slide and scope exclusion as separate text labels. Show the named audit sample counts and the next independent check. No request to grade a slide. Read numbers from data.""",
 'equal-rates': """Draw a standalone scientific slide answering whether a single connection can slow heat exchange when every link conducts equally. Draw the two triangles with one versus three cross-links; make the changed routes visible. Preserve node names and topology. Use the SAME starting heat, time step, and link rate. Give the measured time to halve the gap between group means in each diagram and show both corresponding trajectories on ONE legible set of axes for seconds 0 through 8. Direct labels or clear legend, discrete samples and a half-gap guide. Use data for marks and numbers. Label the earlier weak bridge as a small contextual benchmark showing how much the old coefficient amplified the delay. Define the gap. Title Case headings and concise, large labels. Use as much height as needed, avoid overlaps. No evidenceSlots.""",
 'whole-network': """Make a visual engineering checkpoint with the actual revised heat slide as the dominant evidence. The reader has already chosen curves. Show what changed at the top: the entire graph at 0 and 1 seconds. In a compact secondary comparison show measured seconds to a first panel on the heat and dye prompts before and after the data-driven drawing library. Explain that the paired graphs shown here are an offline replay of the same Luna output; the times are from separate fresh Luna runs. Show the actual first-turn test on a different algorithm: how many parent links remain after halving versus how many halving iterations. End with the actual reader question about whether the new heat slide can stand alone, and identify the next experiment. Use concise Title Case headings and visibly separate the report from the specimen. Supply exactly one evidenceSlots entry keyed 'Updated heat slide' and preserve its aspect ratio, ideally at least 850 of the 1000 units wide. Avoid any duplicate heading/subtitle. Don't manufacture a human approval. Keep text generous and uncrowded.""",
 'network-refinement': """Draw a compact visual experiment report for a reader deciding how Auto Fig should explain change over time. They want strong slides from a first prompt. Lead with the goal and four matched Luna first-panel times, in seconds, baseline to release. Distinguish a missing image from a partial stream. Show the two untouched first-turn times separately. State what improved in the actual content and one failure the blind reviews caught. Finish with the reader decision about comparing the initial few seconds with the whole interval versus reading three node snapshots. Mention the next prospective experiment. Give evidence in short legible labels, ample margins, all within 1000 units. Design a single report panel; the candidate images have separate direct links. No evidence slots. Do not imply four pairs prove dataset-wide success or assign slide acceptance. Use data.matched and data.confirmation directly for the numbers.""",
 'project-exports': """Draw a short visual report to the reader who just exported a graph-diffusion review. Show what one Export click accomplishes in the local project and how a later engineering session knows which exports still need work. Use the actual accepted picture as the main evidence, with one evidenceSlots array entry keyed Approved revision preserving its aspect ratio. Show the number of revisions and feedback events, the decision on the final revision, and how the sealed grader compared with the reader's last preference on the ORIGINAL pair. Keep these two judgments visibly distinct. Use short direct labels and generous margins. The reader wants this to work without sending a file. State the next engineering use. No request to grade again.""",
 'drawer-memory': """Make a one-page scientific brief about testing improvement memory for the DRAWER. Show precisely where the memory is used: Sol proposes an instruction change, Luna draws, Sol inspects the drawings and selects an instruction, Luna tackles unseen prompts. Show the four branches in aligned rows with plain names. Use a compact comparison placing the two held-out tasks in separate columns, with 'pass', 'partial', or 'miss' at each cell (partial only when the stream is partial). Distinguish correct, visibly explained, readable finished images from mere stream completion. If multiple rows carried exactly the same selected instructions, label that and explain why variation between them cannot be an effect of memory in the drawer. Use the rejected edit to give one concrete reason the selectable change failed. Summarize the decision and next experiment. No claim of a winner; a single round per arm is very small. Short legible text, title and labels in clear hierarchies. Keep all text inside 1000 units; use data to generate the table. No image slots.""",
 'review-studio': """Make a compact standalone report on whether an automated judge can pick the diagram our reader prefers. Lead with the discrepancy between improvement on development topics and failure on other topics. Use a small aligned count display identifying the four pairs in each sample, and clearly distinguish match, opposite preference, and undetermined. Give the follow-up experiment's concrete win and losses. Then present the actual two new graph diffusion candidates at natural aspect ratio in evidenceSlots keyed exactly Original and Alternative. Keep them equally prominent and anonymous. Invite the reader to compare the diagrams in the linked room using the one concrete question in the data. Never suggest which one to prefer. Give the decision and next experiment clearly. Use large text and short lines, generous space, and a compact title.""",
 'human-history': """Make a visual handoff about recovering the reader's detailed editorial history. Lead with what was recovered, with the sources labeled clearly. Put the two actual binary-search previews side by side in two evidenceSlots keyed exactly Before and After; maintain aspect ratio and use the exact observed words to show how the reader distinguished clarity from balance, then accepted the revision. The previews are deliberately miniatures of overall composition. Below, compactly report the eight new historical specimens: four preferred revisions, three independent blind reviewers, each compared by total rubric score. Use a count display that makes matches, ties and reversals understandable. Give the decision and next experiment briefly. Keep text large with generous space and spell out what any count measures. Use data and do not overstate generalization. No approval question, no duplicate headers, and no title longer than one line.""",
 'blind-readers': """Author a standalone visual answer to the person whose historical slide decisions were tested. Give a clear takeaway in the headline. First show how often Luna, Terra and Sol recognized three accepted figures and rejected three declined ones. Use aligned, directly labeled counts on the same 0–3 scales. Identify the three paired subjects and what the reviewers actually saw. Distinguish recognizing the subject from agreeing with the reader. Below, show each of the four actual outcomes when Sol compared two versions twice, reversing their order. Use plain language such as 'picked yours twice', 'split', 'picked the other twice'; name the version for FFT and sampling. Keep the conclusion and next trial short. Audience has no knowledge of internal metrics. Use full words, strong type, generous gaps, clear boundaries and few labels. Maximum width 1000; leave room for every label. No evidence slot. No decorative dashboard or generic review request.""",
 'fft-finish': """Make the revised FFT slide itself the visual handoff. Show it at nearly full width, uncropped and undistorted in exactly one evidenceSlots window keyed FFT figure. Use a concise headline and very little outside text. Identify the reader's decision about the eight-sample explanation, the measured change in title lines, and what the phase arrows communicate. Put the next experiment in a single short footer. Leave the evidence window clear and give labels room. The revised export is a local replay of the drawing the reader praised. No question for the reader.""",
 'fft-pairs': """Make a short visual handoff for a reader who correctly suspected the FFT also pairs 2 with 6. Keep the existing title and subtitle on the embedded standalone figure. Give that supplied PNG almost the entire available width, preserving its aspect ratio. Use exactly one evidenceSlots rectangle keyed Revised FFT. Outside it, a concise measured check compares the half-sums for 1/5 with those for 2/6 on the identical input. If color is used, E is blue and T is orange. Explain in one short line that a half-record frequency separation adds half a turn per sample step. Use the supplied next experiment briefly. Keep the outer text subordinate and in bounds; avoid repeating the headline in the program.""",
 'fft-groups': """Make a compact visual handoff. Embed the supplied full standalone PNG nearly full width in one evidenceSlots rectangle keyed Two smaller sums. Preserve its aspect ratio. The reader liked the original title and needs to see its two named quantities first. Outside the actual figure, use very little text. Match its blue even positions and orange odd positions in every mark using the supplied palettes. Use the data to show that both subsets have four input positions and both bins reuse them. Report the independent cosine check compactly and the next experiment. No request to grade a sign flip; no chapter of prose. Draw the outer report through the normal vector API and avoid a duplicate heading inside the program.""",
 'fft-sum': """Give the reader one visual handoff about the revised Fourier figure. They wanted to know what a frequency bin measures and why the sign matters. Let the supplied standalone figure dominate using one evidenceSlots rectangle keyed Fourier sum preserving its aspect ratio. Use a short headline identifying the two ideas of measuring a frequency and computing it efficiently. In very little outside copy say that the same saved eight samples were replayed locally, and both lengths were checked against a direct Fourier sum. Put the two lengths beside their bin labels as concise evidence. Include the next experiment from data in a small line. No rubric, latency claims or generic review request. Keep all text within the drawing area.""",
 'fft-reader-review': """Make a standalone review sheet for someone seeing this FFT experiment for the first time. The reader is deciding whether Luna's picture explains a particular sign change. Use a short headline and lead with the original assignment in plain language: use the same eight signal samples to measure two frequencies. Explain what bin 1 and bin 5 mean; give the expected effect on even and odd samples, so the reader knows what to look for. Label the inset as Luna’s figure and embed the exact, uncropped supplied PNG at nearly full width, maintaining its aspect ratio, using one evidenceSlots rectangle keyed Luna FFT. Under it set the one reader question prominently; identify the bottom section by its name. Explain in plain words what each answer will change. Keep a single subordinate timing line, identified as first-panel times from individual runs. No rubric, numeric grade, unrelated experiments, or request to verify the math. The context and question must make sense without the chat. Fit all labels to their available widths; break long lines yourself. Short Title Case headings.""",
 'advanced-mechanisms': """Make a compact Sol experiment report about whether Luna can expose a difficult dependency in a standalone picture. Embed the actual Fourier figure prominently in exactly one evidenceSlots rectangle keyed FFT candidate; keep its aspect ratio. The outside plate supplies the headline and title, so avoid repeating headers. Show three measured FFT first-panel times with short explanatory labels: baseline missing cross-connections, first computed version with a zero contribution, final distinct outputs. A small separate row should show the result of the reserved sparse elimination test: correct matrix arithmetic but the erased vertex remained in the drawing. Give the decision and next experiment from data. Credit Luna for the embedded image. Keep the labels short and leave margins. Single-run timings in seconds. No request to regrade the simple cutoff.""",
 'threshold-legend': """Make a brief Sol visual handoff for the reader who requested the threshold slide edits. Let the actual updated Luna-derived slide dominate the report. Embed its exact PNG, using one evidenceSlots rectangle keyed Revised slide, with generous width and its natural aspect ratio. Above or below it, compactly show the measured before/after pair of visible spaces between legend entries in the same 2400-pixel export. Use the measured numbers from data. Describe the related symbols, simplified rule and unchanged classification result plainly. The next check with unequal label widths has already been done; show its result succinctly. Future threshold drawings will use the revised layout. The user's feedback resolved this change; no review question. Use a short headline and title and avoid redundant prose or charts crowding the slide.""",
 'scale-transfer': """Draw a brief visual handoff from Sol. Our reader preferred Steps because they could trace a draw from the number line to the outcome. Mark that decision as settled. On a new distribution, 0.48 selects Interactive and 0.49, exactly on a cutoff, starts Retry. The initial live 0.48 headline was wrong and cutoff labels were missing; the updated library labels the selected bounds and computes the headline. Distinguish the local boundary replay from the fresh verification of 0.48. Then show the new task: why a nearby sensor threshold makes an error. The original custom Luna figure falsely claimed a point switched sides, fixed by computing predictions. Show paired seconds to first drawing on the same prompt in a small chart. One live run each, illustrative readings differ. Give the actual new standalone classifier PNG nearly full width using exactly one evidenceSlots rectangle keyed "Decision stump" with its natural aspect ratio. Keep report text and this specimen visibly distinct. Identify the goal, evidence and next step succinctly. Ask only if the classifier specimen works as a standalone introduction to a decision stump. If it does, it becomes a reference for moving cutoffs on a fixed scale. Prefer compact headings, at most a few short labels per section. Avoid overlapping labels and stay inside the canvas. No need to review the sampler again.""",
 'sampling-choice': """Create a reader decision sheet. Lead with the exact decision the reader owns: which diagram makes the 70% chance of C intuitive? The two complete candidate PNGs are provided through evidenceSlots and will be embedded after inference. Show Strip first and Steps second, stacked at near full width at their natural aspect ratios. Label each unambiguously outside the reserved image rectangle. The outside plate already provides headline and title. Readers have been confused by mixing report design with candidates: use a strong distinction. Add one concise line saying these are the same saved Luna drawing with only layout varied between candidates. Use a small two-point speed comparison showing the time from the server request to the first rendered inverse-sampling drawing, custom versus computed, one live run each; both finished. Keep the timings subordinate. In a single line explain that the reader choice sets the default for short labeled intervals, and we will test it on a different distribution. Keep output within 1000 x 1800, leave margins and avoid reprinting captions. Exactly two evidenceSlots, keyed Strip and Steps. No other decision or report for the reader to review.""",
 'outcome-color': """Design a concise visual note whose main content is the actual revised Luna cache slide, provided through evidenceSlots. Give the outer plate a short headline about using color to distinguish an adverse result from simple emphasis, and a brief title crediting the Sol report and Luna slide. Reserve nearly the full width for the actual figure, preserving its aspect ratio; use one evidenceSlots entry with the exact example key. Below it, a compact visual key compares the cache miss (muted red) with an inspection route (neutral, no value judgment). Both saved drawings were replayed locally with no new Luna inference. Keep the fact that only the original explanation was reader-reviewed clear. Mention the next test briefly: an unseen routing prompt with unspecified valence. Do not ask the user to approve again. Be spare, no dashboard, no extra plot or unneeded header labels. Read the facts from data and avoid duplicating the figure’s counts in the report.""",
 'cache-review': """Create a compact project report for the person who found our cache slide confusing. This report is by Sol. The reader will receive Luna’s actual cache slide separately at full size. Do not embed or imitate the candidate. Make the hierarchy unmistakable: a small 'Sol · experiment report' credit; a headline naming the experiment; one large central visual contrasting the rejected zoom representation with a clearly labeled fork to cache and memory. In the original gray bar, viewers could not identify what the gray meant; label it from the reader’s perspective. In the replacement sketch mark both destination counts and the reason the mix changes. Use the actual numbers in data, with units. Include a short, plain-language task above the schematic. Show the single failed initial draw, the time until the retry first produced a drawing, its stream warning, and the separate wording-edit time as small evidence. Declare this a quality correction. The next test is whether a reader can follow the two paths in an unfamiliar routing problem. No request to review this report, generic progress dashboard, or technical jargon. Keep labels within the canvas and plenty of separation between text and arrows. Use structured marks and short labels. The outside plate supplies the headline and title, so leave them out of your drawing code.""",
 'calibrated': """Draw the next project checkpoint on a single warm, readable slide. The reader already accepted Close-ups; show that choice as settled. We tried its principle on two different bank subjects. Use a small paired chart for time to a first panel on probability and Newton: calibrated instructions versus those instructions plus a computed drawing operation. Both old streams ended partial; the new Newton image also had a bad tail. One draw per cell. Spell out the important limitation in a short line. In the largest space, display the actual independent cache example: a 10% share of all accesses becomes a 40% share of misses. The image is an offline layout replay of the original Luna command; the first live image lost the incoming percentage. The reader should see exactly where this comes from. End with one brief question about whether this count-based comparison clears the slide-ready bar. If accepted we can reuse it as an independent reference for population comparisons. Avoid another explanation of the waveform decision. Minimal prose, no technical jargon, no semicolon. Add evidenceSlots:[{key:"Cache misses",x,y,width,height}] to the single vector panel alongside program. Leave this empty rectangle for insertion of the original figure; prefer at least 800 units wide. Use data.examples for the aspect ratio. Read the measured numbers from data.""",
 'latency': """Explain where time went on the four matched Luna development prompts with the full catalog versus the data payload. Draw a per-task paired timeline with true segment lengths on a common axis in seconds. Distinguish waiting until first model text, receiving the rest of the first command, and local rendering. The render segment may be subpixel; use a readable numeric label in ms or a small separate aligned column. These are observed server-side intervals; provider-internal thinking time is unknown. Highlight one comparison that helps the reader understand which delay changed, including any counterexample in the data. Make it self-contained and succinct. Clean completion describes the whole stream; time is to the first panel only. Do not use output tokens as a proxy for first-panel token count.""",
 'selection': """Make a standalone experiment figure comparing three ways to draw: full catalog, retrieved shortlist and data-only payload. Show strict successes as counts out of all requests, and median seconds to the first rendered panel alongside how many panels are timed. Compare the four matched development prompts separately from the two new transfer prompts. The selection teams all use Luna. The payload combines a new contract and a constructive sampler; do not attribute the effect to either alone. The transfer gate requires both new payload drawings to pass. Make clear why the transfer results matter. Distinguish no image, partial and complete. If space permits, use at most one short sentence on parser recovery (a separate offline experiment). Do not imply the available-time median for a single survivor describes all attempts. The drawing width is 1000 units; keep all labels inside it and prefer generous margins.""",
'atlas': """Design one reusable, publication-quality visual ledger for up to ten evaluations per page. Show first rendered panel and successful stream completion on a common time axis in seconds, outcome including failures, and the three review dimensions (fidelity, evidence, readability, each 0–2). Preserve every input row and draw its short key as a distinct text mark. Make missing measurements and unreviewed rows visibly different from zero. Display task, model and condition. data.group distinguishes offline replay from live measurements. data.maxSeconds is a fixed axis maximum across the matching pages. Use sufficiently large text and avoid overlap including long labels like 'particle-trajectory' or 'conservation-flux'. The supplied sample is just one page. Your template must work with 1–10 rows and varying labels and values. Choose a neutral reusable headline and title.""",
'history': """What did the engineering experiments actually teach us? Design a standalone quantitative figure contrasting the two repeated before/after latency pairs and the four matched early instruction variants. Show every repeat of the two speed comparisons. Make clear that fast first marks and successful finished drawings are different. The repeated revised SVD acquired extra panels then failed. On the four-task comparison preserve failed attempts and distinguish fidelity, evidence and readability. Summed scores each out of 8 (four tasks x 2), clean counts out of 4. No folding the unmatched tasks into a cross-model ranking. Select a visual structure the evidence deserves.""",
'comparison': """Design a stand-alone paired experiment figure. Each prompt received one Luna request with each contract. Explain where the guide won or lost on strict success (complete, fidelity=2, evidence=2, legibility>=1). Show paired first-panel times including unavailable first panels, quality scores or their totals, task identities and development versus held-out split. Use actual data for every mark. Choose your own visual structure. Show the reader why aggregate speed alone would conceal failures. The first time measures server-side rendering.""",
}
def draw(name,data,attempt,feedback='',revise=None):
    dest=OUT/'authors'
    dest.mkdir(exist_ok=True)
    file=dest/(name+'-'+str(attempt)+'.json')
    if file.exists():
        raise ValueError('This report attempt already exists. Use its saved commands or choose a new attempt.')
    brief = CROSS_MODEL_REPORT if name == 'harness-transfer' and data.get('crossModel') else REQUESTS[name]
    task=brief+''' Return exactly one complete vector panel using the standard Auto Fig drawing API.
The local renderer binds the supplied JSON object as the JavaScript variable data. Read numbers and labels directly from data. Do not emit a copy, hardcode observed values, or declare data. Use fig.text or other supported marks. The outer plate supplies headline and title. All graphic design and drawing code are yours.'''
    scene=[]
    parent=None
    if revise is not None:
        parent=name+'-'+str(revise)+'.json'
        prior=json.loads((dest/parent).read_bytes())
        scene=prior['commands']
        if (not feedback.strip() or prior.get('error') or prior.get('exportError') or
                len(scene)!=1 or scene[0].get('kind')!='vector'):
            raise ValueError('Revise a completed vector report and provide its requested edit.')
        data=prior['prompt']['data']
        task='Revise the displayed evidence report as requested. Preserve its data and use one editVector command.'
    context=json.loads(input_context([],scene,task))
    # The report author explicitly requests a vector template even when its subject
    # also matches a specialized first-turn calculation.
    context.pop('drawing_contract',None)
    context['data']=data
    if feedback:
        context['review']=feedback
    prompt=json.dumps(context,ensure_ascii=False)
    contract=for_turn(prompt)
    report=dict(model=MODEL,purpose=name,prompt=context,instructions=contract,
                instructionsSha256=hashlib.sha256(contract.encode()).hexdigest(),commands=[])
    if parent:
        report['parent']=parent
    if 'examples' in data:
        # Images are bound after inference; no target image bytes go to the model.
        report['figureImages']={item['key']:base64.b64encode((ROOT/item['path']).read_bytes()).decode('ascii')
                                for item in data['examples']}
    started=time.perf_counter()
    raw=[]
    try:
        with deadline(150):
            stream=stream_http('direct',prompt,lambda u:report.update(usage=u),model=MODEL,instructions_override=contract)
            def chunks():
                for delta in stream:
                    raw.append(delta)
                    yield delta
            try:
                measure(chunks(),report,vector_data=data,scene=scene)
            finally:
                stream.close()
        if len(report['commands'])!=1 or report['commands'][0].get('kind')!='vector':
            raise ValueError('Expected one data-bound vector template.')
    except Exception as exc:
        report.update(error=str(exc))
    report['rawOutput']=''.join(raw)
    report['elapsedMs']=round(1000*(time.perf_counter()-started))
    file.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    if len(report['commands'])!=1 or report['commands'][0].get('kind')!='vector':
        raise RuntimeError(report.get('error','Expected one report panel.'))
    # A complete panel may arrive before a failed stream tail. Preserve the evidence.
    try:
        export(report,file.with_suffix('.png'))
    except Exception as exc:
        report['exportError']=str(exc)
        file.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
        raise
    if report.get('error'):
        raise RuntimeError(report['error'])
    print(file.name,report['elapsedMs'],flush=True)

def replay_report(name,source_attempt,attempt):
    source=OUT/'authors'/f'{name}-{source_attempt}.json'
    dest=OUT/'authors'/f'{name}-{attempt}.json'
    original=json.loads(source.read_text())
    raw=original.get('rawOutput') or '\n'.join(json.dumps(c) for c in original['commands'])
    if dest.exists() or not raw:
        raise ValueError('Use a new attempt number and an original with saved output.')
    report={k:original[k] for k in ('model','purpose','prompt','instructionsSha256','figureImages') if k in original}
    report.update(mode='offline',source=source.name,commands=[])
    try:
        measure([raw],report,vector_data=original['prompt']['data'],scene=original['prompt'].get('scene',[]))
        export(report,dest.with_suffix('.png'))
    except Exception as exc:
        report['error']=str(exc)
        raise
    finally:
        dest.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')


def data_for(name, study=None):
    if name=='kmeans-ste-followup':
        return json.loads((ROOT/'evaluation/data_reporting/kmeans-followup/report-data.json').read_bytes())
    if name=='data-story-refinement':
        return json.loads((ROOT/'evaluation/data_reporting/batch-2-refinement/report-data.json').read_bytes())
    if name in ('compact-composition','composition-release-transfer'):
        from runpy import run_path
        build = 'report_data' if name=='compact-composition' else 'release_data'
        return run_path(str(ENG/'composition/report_data.py'))[build]()
    if name=='first-figure-quality':
        from runpy import run_path
        return run_path(str(ENG/'semantic-frames/quality_audit.py'))['report_data']()
    if name=='data-first-sol':
        from runpy import run_path
        return run_path(str(ENG/'semantic-frames/report_data.py'))['report_data']()
    if name=='library-connection':
        return json.loads((ENG/'library-connection/report.json').read_bytes())
    if name=='sol-api-reference':
        return json.loads((ENG/'sol-api-reference/summary.json').read_bytes())
    if name=='sol-linked-views':
        return json.loads((ENG/'sol-linked-views/summary.json').read_bytes())
    if name=='terra-cost':
        data=json.loads((ROOT/'evaluation/refinement/terra-quality-time/cost.json').read_bytes())
        for row in data['workflows']:
            row.pop('cases')
        return data
    if name=='terra-quality-time':
        return json.loads((ROOT/'evaluation/refinement/terra-quality-time/report.json').read_bytes())
    if name=='quality-time':
        return json.loads((ROOT/'evaluation/refinement/quality-time/report.json').read_bytes())
    if name=='first-figure':
        return json.loads((ENG/'first-figure/assessment.json').read_bytes())
    if name=='state-batches':
        return json.loads((ENG/'structured-state/assessment.json').read_bytes())['report']
    if name=='approved-image':
        return json.loads((ENG/'approved-image/assessment.json').read_bytes())['report']
    if name=='worked-use':
        return json.loads((ENG/'worked-use/assessment.json').read_bytes())
    if name=='qr-factor-roles':
        saved=json.loads((ENG/'qr-factor-roles/assessment.json').read_bytes())
        cases=[dict(name=c['name'],overlapPairs=sum(p['overlapCount'] for p in c['layout']['panels']),
                    clippedLabels=sum(len(p['clipped']) for p in c['layout']['panels'])) for c in saved['cases']]
        return dict(cases=cases, questionForReader=saved['questionForReader'],
                    consequence=saved['consequence'], implementation=saved['implementation'],
                    providerRejections=sum(a['state']=='failed' for a in saved['attempts']),
                    partialFigures=sum(a['state']=='partial' for a in saved['attempts']))
    if name=='reader-question':
        from runpy import run_path
        return run_path(str(ROOT/'evaluation/feedback/reader-question/score.py'))['report_data']()
    if name=='claim-evidence':
        from runpy import run_path
        load = run_path(str(ROOT/'evaluation/feedback/claim-evidence/score.py'))
        return load['report_data']()
    if name=='explanation-brief':
        return json.loads((ENG/'explanation-brief/assessment.json').read_bytes())
    if name=='direction-audit':
        return json.loads((ENG/'direction-audit/assessment.json').read_bytes())
    if name=='structural-review':
        study=json.loads((ENG/'structural-revision/assessment.json').read_bytes())
        return dict(matched=[dict(critic=d['critic'],drawer=d['drawer'],scope=d['scope'],status=d['status']) for d in study['draws']
                             if d['case']=='pulse' and d['arm'] in ('design','design-sol','sol-review')],
                    unrelated=sum(d['case']=='lbfgs' for d in study['draws']),observed=study['observed'],limits=study['limit'],
                    decision='Offer visual advice in Review Studio. Choose the reviewer and drawer independently.',
                    historical='The reader accepted the separate Sol spacing correction in the original export.',offline=study['recoveredRedesign'],next=study['next'])
    if name=='repeat-repair':
        from evaluation.feedback.report import collect
        evidence=json.loads((ROOT/'evaluation/feedback/title-scope/assessment.json').read_text())
        recurrence=next(r for r in collect()['repeatFlags'] if r['theme']=='title-scope')
        return dict(old=evidence['before'],new=evidence['after'],generic=evidence['correct']['generic'],
                    lesson=evidence['correct']['lesson'],cases=len(evidence['cases']),distinct=recurrence['observations'],
                    duplicateRetries=recurrence['repeatedEntries'],missingHistoricOutcomes=2,
                    observation='Both prior requests had no child or recorded cause. A fresh Luna stream ended after three valid edits.',
                    change='Unresolved instructions reach the next model. An error keeps the draft and any valid partial figure.',
                    next='Check future unseen headlines against reader decisions and reopen on the next complaint.')
    if name=='pulse-review':
        from evaluation.learning.readiness import data
        return data()
    if name=='bank-learning':
        from evaluation.learning.checkpoint import report_data
        return report_data()
    if name=='reader-friction':
        from evaluation.feedback.report import audit_data
        return audit_data()
    if name=='harness-transfer':
        from transfer import transfer_evidence
        return transfer_evidence((ROOT / (study or 'evaluation/engineering/generalization-check')).resolve())
    if name=='lbfgs-reader-review':
        data=json.loads((ROOT/'evaluation/refinement/lbfgs-reader.json').read_text())
        room=json.loads((ROOT/'evaluation/human/reader-rooms'/(data['room']+'.json')).read_text())
        events={e['id']:e for e in room['feedback']}
        cited=[key for item in data['items'] for key in item['events']]+data['calibrationEvents']
        revisions={r['id']:r for r in room['revisions']}
        data['sources']={key:dict(value=events[key]['value'],kind=events[key]['kind'],
                                  imageSha256=revisions[events[key]['revision']]['sha']) for key in cited}
        data['stepVotes']=room['automatedChain']['stepAssessments']
        return data
    if name=='critic-chains':
        from evaluation.refinement.results import results
        return results()
    if name=='revision-scope':
        from evaluation.grader.prospective import comparison_objective,UnmatchedObjectives
        room=json.loads((ROOT/'evaluation/human/reader-rooms/heat-slide.json').read_text())
        assert any(e['revision']=='whole-network' and e['value']=='slide-ready' for e in room['feedback'])
        assert any(e['revision']=='equal-rates' and e['value']=='different-question' for e in room['feedback'])
        pairs=[pair for manifest in sorted((ROOT/'evaluation/grader').glob('*/pairs.json'))
               for pair in json.loads(manifest.read_text())]
        matched=sum(bool(comparison_objective(ROOT/pair['before'],ROOT/pair['after'])) for pair in pairs)
        original=ENG/'diffusion-marked-ticks/bottleneck--luna--current.json'
        different=OUT/'authors/equal-rates-3.json'
        try:
            comparison_objective(original,different)
        except UnmatchedObjectives:
            pass
        else:
            raise ValueError('The bridge control should have a separate question')
        return dict(originalQuestion=room['originalObjective'],accepted='Revision 3: reader would use the slide',
                    closed='Revision 4: different question; no quality grade',matchedPairs=matched,
                    archivedPairs=len(pairs),excludedControls=1,
                    next='Check whether the pictures still answer the shared question even when the prompts match.')
    if name=='equal-rates':
        import runpy
        return runpy.run_path(str(ENG/'topology-study/control.py'))['measure']()
    if name=='whole-network':
        from PIL import Image
        p=ENG/'diffusion-marked-ticks/bottleneck--luna--current.png'
        with Image.open(p) as im:
            exemplar=dict(key='Updated heat slide',path=str(p.relative_to(ROOT)),width=im.width,height=im.height,
                          sha256=hashlib.sha256(p.read_bytes()).hexdigest())
        before=data_for('network-refinement')['matched']
        run=json.loads((ENG/'parent-state/halving--luna--current.json').read_text())
        return dict(examples=[exemplar],timing=before[2:],goal='A strong explanatory slide on the first prompt',
                    human='Curves preferred over node snapshots. Full updated network requested.',
                    sameExample='A starts at 10. One second later A has 4, B and C have 3 each. The other group still has zero.',
                    pointerCheck=dict(seconds=round(run['firstRenderedPanelMs']/1000,2),linksBefore=5,linksAfter=3,secondLookupIterations=2),
                    question='Would you use the revised heat slide without narrating the first transfer?',
                    next='Test this shared-state design on a different multi-stage algorithm using independent reviewers.')
    if name=='network-refinement':
        def observation(folder,topic):
            d=json.loads((ENG/folder/(topic+'--luna--current.json')).read_text())
            t=d.get('firstRenderedPanelMs')
            return dict(seconds=round(t/1000,2) if t is not None else None,
                        stream='partial' if d.get('error') and t is not None else
                               'failed' if d.get('error') else 'complete')
        matched=[dict(topic=label,before=observation(base,topic),after=observation('network-release',topic))
                 for base,topic,label in [('ring-baseline','join','Server joins'),
                    ('ring-baseline','failover','Server leaves'),('diffusion-baseline','bottleneck','Heat across a bridge'),
                    ('diffusion-baseline','exchange','Dye in three chambers')]]
        confirmation=[dict(topic=label,**observation('network-confirmation',topic)) for topic,label in
                      [('eviction','Four boundary lookups'),('half-step','Heat two hops away')]]
        return dict(matched=matched,confirmation=confirmation,unit='seconds to first server-rendered panel',
                    findings=['Computing owners fixed a traversal that skipped the wrong server.',
                              'A judge spotted that temperatures already equal inside a group conceal fast mixing.',
                              'A localized heat input makes both fast mixing and slow transfer measurable.'],
                    choice=['Early and full time curves','Three snapshots by node'],
                    next='Use the reader’s choice as a prior on an unfamiliar changing system; check a new prompt and independent judgment.')
    if name=='project-exports':
        from PIL import Image
        ledger=json.loads((ROOT/'evaluation/human/summary.json').read_text())
        room=ledger['exportedReviewRooms']['graph-diffusion']
        r=next(r for r in reversed(list(room['revisions'].values())) if r['judgments'].get('decision',{}).get('value')=='slide-ready')
        path=ROOT/'evaluation/human'/r['image']
        with Image.open(path) as im:
            example=dict(key='Approved revision',path=str(path.relative_to(ROOT)),width=im.width,height=im.height,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        result=next(q for q in ledger['prospectiveReviews'] if q['room']=='graph-diffusion')
        return dict(examples=[example],revisions=len(room['revisions']),feedbackEvents=room['events'],
                    workflow=['Export into the project folder','Index the exact pictures and grades','Track new work until its use is recorded'],
                    grades={k:r['judgments'][k]['value'] for k in ('orientation','mechanism','evidence','legibility')},
                    originalPair=dict(reader=result['readerChoice'],grader=result['sealedPrediction'],agreement=result['result']),
                    nextExperiment='Test whether a drawing of a changing system makes the time steps and their spacing visible.')
    if name=='drawer-memory':
        import csv
        drawer=ROOT/'evaluation/drawer'
        memory=json.loads((drawer/'source-memory.json').read_text())
        with (ENG/'drawer-memory/reviews.csv').open() as f:
            grades=list(csv.DictReader(f))
        rows=[]
        for arm,label in [('cold','Archived seed'),('harness','Evolved instructions'),('roots','Plus problem names'),('full','Plus full history')]:
            decision=json.loads((drawer/'optimizer'/(arm+'--decision.json')).read_text())
            cells=[]
            for topic in ('consistent-hash','cross-validation'):
                grade=next(r for r in grades if r['condition']==arm and r['topic']==topic)
                ok=grade['stream_status']=='complete' and [grade[k] for k in ('fidelity_0_2','evidence_0_2')]==['2','2'] and grade['legibility_0_2']!='0'
                cells.append(dict(topic=topic,result='pass' if ok else 'partial' if grade['stream_status']=='partial' else 'miss',
                                  stream=grade['stream_status']))
            rows.append(dict(arm=label,selected=decision['selected'],contract=decision['sha256'][:8],cells=cells))
        times=[float(g['first_panel_ms'])/1000 for g in grades if g['first_panel_ms']]
        return dict(rows=rows,sourceProblems=len(memory),sourceAttempts=sum(len(p['attempts']) for p in memory),
                    timing=dict(rendered=len(times),attempts=len(grades),minSeconds=round(min(times),1),maxSeconds=round(max(times),1)),
                    development='Union–find path compression',evaluation=['Consistent hashing','Cross-validation leakage'],
                    rejectedEdit='The full-history suggestion fixed the written update, but overlapping arrows hid which pointers changed. Sol kept the parent.',
                    rule='Pass: complete figure, correct mechanism, visible evidence and readable labels.',
                    decision='Keep full memory in the comparison. This pilot cannot justify removing it.',
                    nextExperiment='Repeat matched continuations on independent topic families. Track source regressions, quality, latency and cost.')
    if name=='review-studio':
        from collections import Counter
        from PIL import Image
        grader=ROOT/'evaluation/grader'
        study=json.loads((grader/'outcome.json').read_text())
        rounds=json.loads((grader/'rounds/001/selection.json').read_text())
        queued=json.loads((grader/'graph-wave/queue.json').read_text())[0]
        samples=[]
        for phase,topics in [('development','FFT, cache misses, timing jitter, sampling'),
                             ('transfer','BVH and octree, binary search, two four-card codes')]:
            for version,rows in study[phase].items():
                counts=Counter(row['result'] for row in rows.values())
                samples.append(dict(phase=phase,topics=topics,grader=version,pairs=len(rows),
                                    matched=counts['match'],opposite=counts['reverse'],undetermined=counts['abstain']))
        examples=[]
        for label,entry in zip(('Original','Alternative'),queued['images']):
            with Image.open(ROOT/entry['path']) as img:
                examples.append(dict(key=label,path=entry['path'],width=img.width,height=img.height,sha256=entry['sha256']))
        return dict(samples=samples,examples=examples,
                    procedure='Judge sees only the two pictures, twice in opposite orders. Both choices must agree.',
                    refinement=dict(fixed=rounds['fixed'],lost=rounds['missed'],selected=rounds['selected']),
                    decision='Keep automated preferences for triage. Neither proposed change earned promotion.',
                    nextExperiment='Compare a prediction recorded in advance with a new preference on graph diffusion.',
                    question='Which drawing makes it easier to tell where heat flows next and why?')
    if name=='human-history':
        human=ROOT/'evaluation/human'
        history=json.loads((human/'summary.json').read_text())
        evidence=json.loads((human/'evidence.json').read_text())
        cases=history['historicalModelComparisons']
        counts={key:sum(row['result']==key for family in cases.values() for row in family.values())
                for key in ('matches','tie','reversed')}
        examples=[dict(key=key,**{k:evidence[case][k] for k in ('path','width','height','sha256')})
                  for key,case in [('Before','T034'),('After','T035')]]
        return dict(examples=examples,conversationReviewTurns=history['annotatedConversationTurns'],
                    studioFollowups=history['studioFollowups'],branchPreferences=history['preferredBranchSelections'],
                    observations=history['observations'],recoveredPreviews=history['historicPreviews'],
                    beforeWords=['For readability and understandability, this is exactly what I want.',
                                 'it is kind of ugly.'],afterWords='Perfect.',
                    models=['Luna','Terra','Sol'],families=['BVH and octree','Binary search','Four-card color code','Four-card parity code'],
                    counts=counts,decision='Keep the individual reader observations. Total scores often missed a preferred revision.',
                    nextExperiment='Test a separate question about visual balance on another topic.')
    if name=='blind-readers':
        import csv
        blind=ROOT/'evaluation/blind'
        study=json.loads((blind/'results.json').read_text())
        with (blind/'prompt-audit.csv').open() as stream:
            audit=list(csv.DictReader(stream))
        config=json.loads((blind/'calibration.json').read_text())
        counts=[]
        for model,result in study['single'].items():
            c=result['confusion']
            counts.append(dict(model=model.title(),acceptedRecognized=c['truePositive'],declinedRecognized=c['trueNegative'],
                               acceptedTotal=c['truePositive']+c['falseNegative'],declinedTotal=c['trueNegative']+c['falsePositive']))
        pairs=[dict(topic=next(c['name'] for c in config['figures'] if c['family']==family),result=row['result'])
               for family,row in study['paired'].items()]
        return dict(counts=counts,pairs=pairs,topicsRecovered=sum(r['topic_identifiable']=='yes' for r in audit),
                    reviews=len(audit),subjects='FFT, cache misses and timing jitter',
                    fftChoice='Revised phase arrows',samplingChoice='Sol chose Strip; reader chose Steps',
                    decision='Use blind readings to find ambiguities. Keep slide approval with the reader.',
                    nextExperiment='Seal predictions on a new topic before the reader sees either version.')
    if name=='fft-finish':
        from PIL import Image
        path=ENG/'fft-accepted/fft--luna--current.png'
        with Image.open(path) as im:
            example=dict(key='FFT figure',path=str(path.relative_to(ROOT)),width=im.width,height=im.height,
                         sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        return dict(examples=[example],headlineLines=dict(before=2,after=1),
                    decision='Keep the eight-sample FFT explanation as a reader-approved reference.',
                    revision='The phase arrows show which terms reverse. The extra caption was removed.',
                    nextExperiment='Test the same explanation at sixteen samples.')
    if name=='fft-pairs':
        from PIL import Image
        from butterfly import display,fft_pair
        path=ENG/'fft-pair-rule/fft--luna--current.png'
        cmd=json.loads(path.with_suffix('.json').read_text())['commands'][-1]
        with Image.open(path) as im:
            example=dict(key='Revised FFT',path=str(path.relative_to(ROOT)),width=im.width,height=im.height,
                         sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        pairs=[]
        for k in (1,2):
            even,_,odd,_,_=fft_pair(cmd['samples'],k)
            pairs.append(dict(indices=[k,k+len(cmd['samples'])//2],even=display(even),odd=display(odd)))
        return dict(examples=[example],pairs=pairs,nextExperiment='Check the same pairing rule with sixteen samples.')
    if name=='fft-groups':
        from PIL import Image
        path=ENG/'fft-shared-sums/fft--luna--current.png'
        cmd=json.loads(path.with_suffix('.json').read_text())['commands'][-1]
        with Image.open(path) as im:
            example=dict(key='Two smaller sums',path=str(path.relative_to(ROOT)),width=im.width,height=im.height,
                         sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        n=len(cmd['samples'])
        return dict(examples=[example],evenPositions=list(range(0,n,2)),oddPositions=list(range(1,n,2)),
                    evenPalette=['#355f97','#eff5fb'],oddPalette=['#99511b','#fcf3e9'],
                    bins=[cmd['k'],cmd['k']+n//2],decision='Introduce each reusable sum before comparing its outputs.',
                    check='Single cosine: E = T = 2. Bin 1 has magnitude 4; bin 5 has magnitude 0.',
                    nextExperiment='Check whether the same ordering clarifies another mathematical decomposition.')
    if name=='fft-sum':
        from PIL import Image
        import numpy as np
        path=ENG/'fft-sums/fft--luna--prior.png'
        saved=json.loads((path.parent/'fft--luna--current.json').read_text())
        panel=next(c for c in saved['commands'] if c.get('kind')=='butterfly')
        samples=np.array(panel['samples'])
        n=len(samples)
        bins=[panel['k'],panel['k']+n//2]
        direct=[abs(np.sum(samples*np.exp(-2j*np.pi*k*np.arange(n)/n))) for k in bins]
        with Image.open(path) as im:
            example=dict(key='Fourier sum',path=str(path.relative_to(ROOT)),width=im.width,height=im.height,
                         sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        return dict(examples=[example],bins=bins,lengths=[float(f'{v:.3g}') for v in direct],
                    assignment='Show what a Fourier coefficient measures and how the FFT obtains a pair of them.',
                    decision='Connect each shared term to the frequency measurement it helps compute.',
                    nextExperiment='Test those links on a signal that has a single tone.')
    if name=='fft-reader-review':
        experiment=data_for('advanced-mechanisms')
        candidate=dict(experiment['examples'][0],key='Luna FFT')
        run=json.loads((ROOT/candidate['path']).with_suffix('.json').read_text())
        return dict(examples=[candidate],originalPrompt=run['prompt'],
                    assignment='Show how eight samples give two frequency measurements.',
                    comparison='Bin 1 measures one cycle across the samples. Bin 5 measures five.',
                    expected='The even-index contribution stays the same. The odd-index contribution switches sign.',
                    question='Does “Why the Sign Flips” show you why the odd contribution reverses when you move from bin 1 to bin 5?',
                    ifClear='Keep the compact wheel for this explanation.',
                    ifUnclear='Redraw one even sample and one odd sample so you can compare their turns directly.',
                    firstPanelSeconds=[experiment['fftFirstPanelSeconds'][i] for i in (0,2)])
    rows=records()
    if name=='advanced-mechanisms':
        from PIL import Image
        batches=('mechanisms','mechanism-verification','mechanism-examples')
        path=ENG/batches[-1]/'fft--luna--current.png'
        with Image.open(path) as im:
            image=dict(key='FFT candidate',path=str(path.relative_to(ROOT)),width=im.width,height=im.height,
                       sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        times=[next(r['first'] for r in rows if r['group']==b and r['topic']=='fft') for b in batches]
        return dict(examples=[image],fftFirstPanelSeconds=times,
                    checks=['Missing cross-connections','Zero odd contribution; equal outputs','Both contributions visible; distinct outputs'],
                    reservedResult='Sparse elimination: correct −¼ matrix entry; eliminated vertex still drawn.',
                    decision='Use an FFT example in which the odd samples contribute to both outputs with opposite signs.',
                    nextExperiment='Trace a graph edit and its matrix change from a single saved state.')
    if name=='threshold-legend':
        from PIL import Image
        path=ENG/'threshold-final/decision-stump--luna--current.png'
        with Image.open(path) as im:
            example=dict(key='Revised slide',path=str(path.relative_to(ROOT)),width=im.width,height=im.height,
                         sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        measures=json.loads((ENG/'threshold-final/spacing.json').read_text())
        return dict(examples=[example],measurements=measures,decision='Use the compact measured key for future threshold drawings.')
    if name=='scale-transfer':
        from PIL import Image
        calibration=json.loads((ENG/'threshold-calibration.json').read_text())
        path=ROOT/calibration['candidate']
        with Image.open(path) as im:
            example=dict(key='Decision stump',path=calibration['candidate'],width=im.width,height=im.height,sha256=calibration['sha256'])
        times={}
        for batch in ('scale-transfer','threshold-verification','sampling-verification'):
            row=next(r for r in rows if r['group']==batch)
            times[batch]=dict(firstSeconds=row['first'],stream=row['status'])
        return dict(examples=[example],readerChoice=json.loads((ENG/'sampling-calibration.json').read_text())['reader_answer'],
                    times=times,inside=dict(draw=.48,bounds=[.46,.49],outcome='Interactive'),
                    boundary=dict(draw=.49,bounds=[.49,.51],outcome='Retry'),question=calibration['question'])
    if name=='sampling-choice':
        from PIL import Image
        decision=json.loads((ENG/'sampling-calibration.json').read_text())
        examples=[]
        for key, rel in decision['candidates'].items():
            path=ROOT/rel
            with Image.open(path) as im:
                examples.append(dict(key=key,path=rel,width=im.width,height=im.height,
                                     sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        measured={}
        for variant,batch in [('custom','inverse-sampling'),('computed','partition-sampling')]:
            r=next(r for r in rows if (r['topic'],r['group'])==('inverse-cdf',batch))
            measured[variant]=dict(firstSeconds=r['first'],stream=r['status'])
        return dict(examples=examples,times=measured,question=decision['question'],prompt=decision['prompt'],
                    next='Set the sparse-layout default, then test a different distribution.')
    if name=='outcome-color':
        from PIL import Image
        p=ENG/'outcome-color/cache-misses--luna--current.png'
        with Image.open(p) as im:
            example=dict(key='Revised cache slide',path=str(p.relative_to(ROOT)),width=im.width,height=im.height,
                         sha256=hashlib.sha256(p.read_bytes()).hexdigest())
        review=json.loads((ENG/'cache-calibration.json').read_text())['route_review']
        transfer=json.loads((ENG/'color-transfer/exposure-sampling--luna--current.json').read_text())
        return dict(examples=[example],reader=review['reader_answer'],transfer=dict(
            firstSeconds=transfer['firstRenderedPanelMs']/1000,neutral=True,focus=transfer['commands'][0]['focus'],
            predeclaredFocus='Visible',completeSeconds=transfer['totalMs']/1000),cases=[
            dict(topic='Cache misses',selected='Adverse outcome',color='red'),
            dict(topic='Bottle inspection',selected='Ordinary destination',color='neutral')],
            offlineReplays=2,next='Check whether a named comparison stays in focus on a new subject.')
    if name=='cache-review':
        def load(batch):
            return json.loads((ENG/batch/'cache-misses--luna--current.json').read_text())
        initial, retry, edit = (load(batch) for batch in ('destinations','destination-example','destination-edit'))
        panel=edit['commands'][0]
        total=sum(group['total'] for group in panel['groups'])
        misses=sum(group['selected'] for group in panel['groups'])
        return dict(prompt=retry['prompt'],scope='Standalone cache figure',
                    reader=json.loads((ENG/'cache-calibration.json').read_text())['reader_answer'],
                    total=total, hits=total-misses, misses=misses, groups=panel['groups'],
                    firstAttempt=initial['error'], retryFirstSeconds=retry['firstRenderedPanelMs']/1000,
                    retryComplete=not bool(retry.get('error')), editSeconds=edit['totalMs']/1000,
                    candidates=[dict(key='Luna’s cache slide',path=str((ENG/'destination-edit/cache-misses--luna--current.png').relative_to(ROOT)))])
    if name=='calibrated':
        from PIL import Image
        example=ENG/'cohort-replays/cache-misses--luna--current.png'
        with Image.open(example) as im:
            examples=[dict(key='Cache misses',path=str(example.relative_to(ROOT)),width=im.width,height=im.height,
                           sha256=hashlib.sha256(example.read_bytes()).hexdigest())]
        comparisons=[]
        for topic,batch in [('bayes','cohort-transfer'),('newton','tangent-transfer')]:
            pair=dict(topic=topic)
            for name_,source in [('instructions','calibrated'),('computed',batch)]:
                r=next(r for r in rows if (r['group'],r['topic'],r['arm'])==(source,topic,'current'))
                pair[name_]={k:r[k] for k in ('first','status','scores')}
            comparisons.append(pair)
        calibration=json.loads((ENG/'slide-calibration.json').read_text())
        return dict(accepted=calibration['reader_answer'],comparisons=comparisons,examples=examples,
                    note='Each comparison is a single live draw per condition. The cache specimen is an offline replay.',
                    next='Use independently accepted examples to grade future subjects.')
    if name=='atlas':
        return next(data for data,_ in atlas_pages(rows) if data['group']=='runs')
    if name=='history':
        paired=[]
        for topic,arm in [('cdf','native'),('svd','discovery')]:
            for group in ('runs','repeats'):
                for cond in ('baseline',arm):
                    r=next(r for r in rows if (r['topic'],r['model'],r['group'],r['arm'])==(topic,'luna',group,cond))
                    paired.append({k:r[k] for k in ('topic','group','arm','first','status')})
        arms=[]
        for arm in ['baseline','library','witness','compact']:
            group=[r for r in rows if r['group']=='runs' and r['model']=='luna' and r['arm']==arm
                   and r['topic'] in ('cdf','svd','kd-tree','pipeline')]
            if len(group)!=4:
                raise ValueError('Missing one of the four matched historical cells.')
            arms.append(dict(arm=arm,n=len(group),clean=sum(r['status']=='complete' for r in group),
                             scores=[sum(r['scores'][j] for r in group) for j in range(3)]))
        return dict(paired=paired,arms=arms)
    if name=='latency':
        pairs=[]
        for r in rows:
            if r['group']!='payload':
                continue
            pair=dict(topic=r['topic'])
            for group,arm in [('selection','current'),('payload','payload')]:
                ref=next(x for x in rows if (x['group'],x['arm'],x['topic'])==(group,arm,r['topic']))
                d=json.loads((ROOT/ref['path']).read_text())
                first_text=d['firstTextMs']
                ready=d['firstRenderedPanelMs']
                draw_ms=d['panels'][0]['renderMs']
                pair[arm]=dict(firstTextMs=first_text,remainingCommandMs=round(ready-first_text-draw_ms,2),
                               localRenderMs=draw_ms,firstPanelMs=ready,status=ref['status'])
            pairs.append(pair)
        return dict(pairs=pairs,clock='Intervals begin at server request. Times in milliseconds.')
    if name=='selection':
        groups=[]
        for phase,batch,arm,label in [
                ('Development','selection','current','Full catalog'),
                ('Development','selection','shortlist','Shortlist'),
                ('Development','payload','payload','Data payload'),
                ('Transfer','confirmation','current','Full catalog'),
                ('Transfer','confirmation','payload','Data payload')]:
            subset=[r for r in rows if r['group']==batch and r['arm']==arm]
            if len(subset)!=(4 if phase=='Development' else 2) or any(not r['scores'] for r in subset):
                raise ValueError('Wait for all scored trials in '+batch)
            times=[r['first'] for r in subset if r['first'] is not None]
            cells=[dict(topic=r['topic'],seconds=r['first'],outcome=r['status'],
                        passed=r['status']=='complete' and r['scores'][:2]==[2,2] and r['scores'][2]>=1) for r in subset]
            groups.append(dict(phase=phase,arm=label,attempts=len(cells),panels=len(times),
                               medianSeconds=median(times) if times else None,passes=sum(c['passed'] for c in cells),cells=cells))
        replay=[r for r in rows if '/round2-replays/' in r['path']]
        return dict(groups=groups,strict='Complete stream, full fidelity and evidence, legibility at least 1/2',
                    transferGate='Both new payload trials must pass and median first panel must beat the full catalog.',
                    offlineRecovery=dict(attempts=len(replay),rendered=sum(bool(r['image']) for r in replay),
                                         passed=sum(r['scores'][:2]==[2,2] and r['scores'][2]>=1 for r in replay)))
    topics={r['id']:r for r in json.loads((ENG/'prompts.json').read_text())}
    pairs=[]
    for topic in sorted({r['topic'] for r in rows if r['group']=='round2'}):
        pair=dict(topic=topic,split=topics[topic]['split'])
        for arm in ('native','fieldguide'):
            r=next(r for r in rows if (r['group'],r['topic'],r['arm'])==('round2',topic,arm))
            if r['scores'] is None:
                raise ValueError('Finish independent scoring before asking Sol to report.')
            pair[arm]={k:r[k] for k in ('first','end','scores','status')}
            f,e,l=r['scores']
            pair[arm]['pass']=r['status']=='complete' and (f,e)==(2,2) and l>=1
        pairs.append(pair)
    return dict(pairs=pairs)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name',choices=[*REQUESTS,'handoff'])
    parser.add_argument('--attempt',type=int,default=1)
    parser.add_argument('--feedback',default='')
    prior=parser.add_mutually_exclusive_group()
    prior.add_argument('--replay-attempt',type=int,help='Render a saved report response locally.')
    prior.add_argument('--revise-attempt',type=int,help='Send a focused edit of an earlier vector report to Sol.')
    parser.add_argument('--study',help='Project-relative matched study folder for a harness-transfer report.')
    args=parser.parse_args()
    name=args.name
    if name=='handoff':
        approved=json.loads((OUT/'approved.json').read_text())
        previous=json.loads((OUT/'authors'/approved['handoff']).read_text())
        name=previous['purpose']
        if name=='harness-transfer' and not args.study:
            args.study=previous['prompt']['data']['study']
    if args.replay_attempt is not None:
        replay_report(name,args.replay_attempt,args.attempt)
    else:
        draw(name,data_for(name,args.study),args.attempt,args.feedback,args.revise_attempt)
