# Auto Fig

A local figure studio that turns speech and typed passages into labeled static Matplotlib figures. The included swept collision and self-collision examples connect geometry, a candidate mask and the resulting work list. Live drawing uses the selected inference provider.

## Run locally

Use Python 3.9+ and a browser. The Codex backend also needs the Codex CLI on PATH. This checkout has a project virtual environment. For a fresh installation run the first two commands once.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

Open http://127.0.0.1:8765. Use the same browser and address to keep access to the same session library. Set PORT to change the port. Set AUTOFIG_NAME to change the visible project name and the name used to register a new ChatGPT connection.

Click **Connect ChatGPT** to authorize this installation. Review Studio draws with the drawer chosen in its header: Claude Opus 5.5 at medium effort when a Claude API key is connected, and Sol through direct Responses otherwise. Both receive the same instructions and input. The choice is remembered in the browser. For dictation, grant microphone permission in a browser that supports speech recognition. Its speech service may process audio online.

## Develop the drawing skill

Open [Review Studio](http://127.0.0.1:8765/review.html). Under **New figure**, type or dictate a prompt or select an item from a saved transcript. **Draw figure** starts a new review with Sol and Compact. **Saved reviews** lists review rooms and refinement chains. It also lets you export older conversations and open their completed figures using the same browser and address where they were saved.

**Save comment** records an observation. **Draw revision** sends your instruction, the selected picture and its conversation to Sol. Click a revision to revisit or branch from it. **Compare with parent** puts the two figures side by side. **Export review** saves their PNGs, drawing commands and dated feedback. The **Data reporting** tab opens cases with a reference figure in Review Studio.

The [grader experiments](evaluation/grader/README.md) test automated recommendations against recorded reader preferences. The [experiment atlas](evaluation/report/README.md) includes attempts, failures and offline replays.

The drawer receives [drawing guidance](drawing.md) and a [compact API reference](drawing-api.md). Add reusable Matplotlib primitives in `figures.py`.

## Portable skill

[skills/auto-fig](skills/auto-fig/README.md) packages the drawing library for any agent and any drawing model, outside this app: the workflow and style guide, the drawing contract, worked examples, and `scripts/autofig.py`, which renders a figure to PNG and runs the machine check with its own copy of the renderer. Its generated files come from this project's sources: after changing the renderer, `drawing-core.md`, `drawing-data.md`, `drawing-standards.md`, `kit/` or an example, run `.venv/bin/python skill_kit.py build`. The tests fail while the copy is out of date. It is published alone, under the MIT license, at https://github.com/arudich/auto-fig-skill: after committing, run `.venv/bin/python skill_kit.py publish`, which pushes it under the account's GitHub no-reply address.

## Inference transports for development

| Setting | Credential source | Runtime |
| --- | --- | --- |
| Codex App Server | Local Sign in with ChatGPT grant | One stdio process and thread per active run. Turns carry recent passages, the newest passage and current scene. |
| ChatGPT · Direct Responses | Same grant | Streams the public Responses API directly. Client carries the scene and recent transcript context. |
| User API key | AUTOFIG_USER_API_KEY environment variable | Streams Responses using the user’s API billing account. |
| Application API key | AUTOFIG_MANAGED_API_KEY environment variable | Streams Responses using the application billing account. |
| Ollama | User’s local Ollama service | Streams /api/chat at 127.0.0.1:11434. Install and load the selected model separately. |

AUTOFIG_CODEX_EFFORT selects the Codex reasoning effort and defaults to low. Review revisions carry up to 48,000 characters of prior context and the current scene.

AUTOFIG_MODEL selects the default OpenAI model for development clients that omit a model ID. Review Studio uses one drawing pass per request, by Claude Opus 5.5 or Sol 6.2, and can request a separate Sol visual review. AUTOFIG_OLLAMA_MODEL defaults to qwen2.5:7b.

## Latency measurements

Each completed JSON object is decoded as soon as its closing brace arrives. The server draws each complete panel immediately in a warm Matplotlib process, caches its SVG and includes it in the stream. The browser composes the figure while inference continues. A fresh Codex session can prepare its thread before the first passage. A no-op completes a turn without a redraw. Finalized microphone passages enter the transcript immediately, including while another turn is running. Interim recognition stays visible without starting speculative inference.

| Measurement | Start and end |
| --- | --- |
| Transcription | Speech onset to final recognition result, including spoken duration. Uses audio start or first interim when speech onset is unavailable. Exports also include endpointLatency when the browser reports a speech-end event before final recognition. |
| First model text | Turn dispatch to receipt of the first provider text delta notification. Includes setup, network and model wait. |
| First command | Turn dispatch to the first parsed drawing command at the browser. Excludes no-op. |
| First visible change | Turn dispatch to the first paint opportunity after a scene mutation, estimated with successive animation frames. |
| Panel render | Server time to render or retrieve the most recent panel of the turn. |
| Generation | Output characters per second between first provider text delta and stream completion. |
| End-to-end | Speech onset, or typed submission, through the first visible change. Includes queueing. When the browser omits speech onset, timing uses the earliest available capture or interim event, falling back to final recognition. |

The example has no measured inference latencies. Successful no-op turns have no first-change measurement. Browser paint timing is an estimate. Replay measures inference and rendering using saved text.

## Distribution boundaries

The static frontend in web/ uses a small HTTP/NDJSON contract. The Python service binds to loopback and checks request host and origin. A desktop wrapper can launch the same service and display the same UI. An eventual hosted service can retain the frontend, command schema and provider interface while supplying authenticated, user-scoped storage, request authorization and managed credentials. Keep subscription token handling in each user’s own runtime. The source includes the local host and browser UI. Native installers and a multi-user hosted deployment are future work.

| Component | Source |
| --- | --- |
| Local OAuth registration, credential renewal and disconnect | auth.py |
| HTTP and persistent Codex transports | providers.py |
| Turn routing and incremental command decoding | app.py |
| Speech capture, scene state/rendering and local persistence | web/transcription.js, web/scene.js, web/store.js |
| Review Studio and saved work | web/review.js, web/review-library.js, review_studio.py |
| Drawing instructions and comparison fixture | drawing.md, figures.py, web/plates.js, web/examples.json |

See [the authentication investigation](AUTHENTICATION.md) for supported subscription endpoints, current developer terms and deployment constraints.

## Drawing harness

[Open Luna’s reservoir plot from the 3.04-second trial](examples/luna-reservoir.png)

The drawer receives the [plotting standards](drawing-standards.md), the active drawing brief, and command signatures for the current task. Query the local reviewer API with `GET /api/harness?q=latency`, or run `.venv/bin/python harness.py subtitle`. Omit the query for all capabilities and review records. The revision identifies the exact instruction text. The reviewer’s memory follows the paper’s distinction between the drawing policy and the history used to improve it. [Self-Improvement Memory, §3](https://arxiv.org/html/2611.18856v1)

For one development passage, run the following from the project directory. The live command spends the connected account’s allowance once. Replay renders the saved commands locally.

```sh
.venv/bin/python trial.py --live 'Your development passage' > trial.json
.venv/bin/python trial.py --replay trial.json
```

Compare first text, first rendered panel, complete time and provider token counts. The app measures browser-visible changes separately. Record each diagnosis, edit, prediction, model, context and observed outcome in `harness-memory.json`; leave untested outcomes null. Inspect whether the figure answers the question, shows the mechanism, and can be read on its own. Tune on development passages. Reserve separate prompts for evaluation and report their results before using their feedback to revise the harness. Use Sol 6.2 for new live evaluations. Compare instruction changes on the same passages and distinguish single observations from repeated measurements.

### Fast previews and offline refinement

Add **Use the composition API.** to a new prompt to try the compact drawing reference. Sol plans named blocks in reading order, and the renderer fits them with shared colors and data. A composition can combine plots, tables, flow diagrams, step sequences and custom spatial drawings. Follow-up edits can change one block, update a shared input or recolor a named quantity. Inspect a saved composition with `.venv/bin/python harness.py --layout command.json`. [Composition reference](drawing-composition.md) · [Research procedure](evaluation/engineering/composition/research.md)

A fresh point/window search can retrieve the short spatial drawing contract. It supplies the same points and windows to each view. The local renderer fits group bounds, splits occupied cells at their midpoints, and computes candidate and exact-hit labels. These maps use normalized XY coordinates and describe a planar slice when points share depth. Existing scenes retain the complete editing vocabulary.

Use `export_trial.py report.json first.png --first` and `export_trial.py report.json complete.png` with the project Python and local Chrome/Chromium to inspect the actual first and final figures independently. Both exports replay the original commands. For a comparison, pin the passage and record the contract, reasoning effort, first text, first rendered panel, local render time and whether the response finished.

Before spending allowance, replay saved commands, run the tests, and inspect the exported first frame with the caption covered. Can you locate the input, see each decision, and read the output directly? Check coordinates and membership against source facts independently of the renderer. The randomized geometry test compares both indexing strategies to exhaustive point selection on 250 synthetic scenes. This tests the arithmetic; visual quality still requires inspection. Use single live trials for a specific unresolved hypothesis. Keep evaluation prompts separate and score their first outputs before editing the harness.

### Reviewed reference figures

Run a new text prompt through Sol with `.venv/bin/python evaluate_drawer.py --draft prompt.md --out evaluation/review`. Registered topics such as `binary-search` also default to Sol 6.2. Both use the direct subscription transport, the drawing contract and the studio renderer. Each invocation makes one request. Output files use stable model and condition names and are overwritten on revision.

For a handoff, pass the same topic or draft, `--revise PATH_TO_SOL_REPORT --feedback "your critique"`. For a single-panel draft, `--fields headline setup` locks all other fields during the merge. Keep independent first attempts and reviewed handoffs distinct when comparing results. Inspect the exported PNG and check the actual decisions, membership, and outcome before accepting a figure.

Use `--style` on a registered topic to attach the fixed swept-collision figure from the separate example pool. The four reviewed topics are binary search, spatial trees, majority-color encoding, and same-suit encoding. No target PNG goes to the model. Keep swept collision and its variants out of the scored pool. Use identical prompt, model, reasoning effort, contract and renderer for paired trials. First-render latency is measured server-side.

### Comparing models in the browser

Open **Compare models** in the studio. Choose Luna, Sol, Astra, or another model ID supported by the selected backend. Start with a saved test prompt, a studio transcript, or a new conversation. The shared composer sends to every selected model concurrently. Each model also has a private composer, figure, and conversation history. Switching conversations or temporarily deselecting a model preserves its work in this browser.

**Review rendered figure** sends a PNG of that model’s current figure together with your private instruction. It uses one additional turn on the selected model. Leave the instruction empty for a visual critique and revision. Image input requires a vision-capable model. The drawer can use a custom vector panel for illustrations that need their own geometry. Its JavaScript runs locally in QuickJS and emits static SVG marks.


Mark a preferred turn for each model and add review notes before choosing **Export tuning data**. The versioned JSON includes the source passages, shared request groups, per-model inputs, effective harness instructions and context, streamed model output, resolved drawing commands, before/after scenes, errors, timings, available usage counts, notes, and self-contained final and preferred SVGs. Locally resolved edits are identified in the turn context.

### Sol and Claude on approved slides

Open [Model comparison](http://127.0.0.1:8765/models.html). It lists every revision whose latest reader decision is **slide-ready**. For each one, **Draw with both** sends Sol and Claude the identical first-draw request that Review Studio sends for the room's original question: the same instructions and input JSON, compact mode, and the pinned dataset for data-reporting rooms. The approved slide appears beside the two fresh drafts at the same width. It is often the product of several revisions, while each fresh draft is a single first draw.

Paste a Claude API key on the page, or set `ANTHROPIC_API_KEY` before starting the server. A pasted key is checked with one Models API call and stored at `~/.config/auto-fig/anthropic.json` with owner-only permissions. Claude defaults to `claude-opus-5-5` with adaptive thinking and **medium** effort. Change either on the page, or set `AUTOFIG_CLAUDE_MODEL`. Both arms share the same 300-second limit and the same parser. Markdown code-fence lines around the JSON are removed for both arms, and the record notes when that happened.

Each attempt, including failures, is saved under `evaluation/model-comparison/runs/ROOM/REVISION/` with its raw output, resolved commands, rejected commands, usage, first-text and first-panel latency, and the hashes of the exact input and instructions (stored once under `inputs/` and `instructions/`). The page also saves the rendered PNG. Reader choices go to `judgments.jsonl` in the same folder, together with the run IDs that were on screen.

### The plotting library, with and without

Open [Library ablation](http://127.0.0.1:8765/ablation.html). Each study draws the same prompts with different versions of the drawing contract and lists time, tokens, first-draw figures and every figure side by side, with offline renderer replays kept apart from live attempts. A note box under each prompt saves your own reading. [How to run a study and what the pilots found](evaluation/engineering/library-ablation/README.md)

### Engineering prompt bank

The [data-reporting benchmark](evaluation/data_reporting/README.md) pairs fixed datasets with grading references. Run a case with `.venv/bin/python evaluate_drawer.py --data-case penguin-bill-trends --out evaluation/data_reporting/runs`.

The comparison page includes 100 prompts grouped by engineering domain. Choose a starting point to load its passage. Each benchmark record also has an evaluator-only criterion and a development or holdout designation. The comparison page sends only the passage to the drawer. [Prompt bank](evaluation/engineering/prompts.json) · [Study design](evaluation/engineering/design.md) · [Results and figures](evaluation/engineering/results.md)

Run selected live cells with the connected subscription from the project directory. Existing cells in the output folder are reused. Choose a fresh output folder for an independent repetition. Reserved prompts require an explicit flag.

```sh
.venv/bin/python evaluation/engineering/pilot.py --model sol --condition current kd-tree --out /tmp/autofig-sol-evaluation
.venv/bin/python evaluation/engineering/replay.py evaluation/engineering/runs/svd--terra--computed.json --out /tmp/autofig-replay
```

### Visual experiment reports

[Open the current project handoff (PNG)](evaluation/report/progress.png) or [inspect the complete report and run atlas](evaluation/report/README.md). Sol designs the plots using Auto Fig’s production drawing harness. The local publisher binds the measured records into Sol’s saved drawing program and exports the pages with the studio PNG compositor.

After a run or review batch, use `.venv/bin/python evaluation/report/publish.py` to refresh the atlas without model requests. New benchmark batches belong under `evaluation/engineering/`; use the existing review CSV layout. Missing reviews remain blank. For a new report design, run `.venv/bin/python evaluation/report/draw.py --help`, inspect Sol’s PNG against its data, and select the accepted attempt in `evaluation/report/approved.json`. Keep every authoring attempt and freeze summary plots with their original data.

## Shared project exports

**Export review**, **Export tuning data**, **Export current run**, **Save PNG** and **Save SVG** save to the project’s [exports folder](exports/). Each button reports the saved path. The [intake index](exports/index.json) records each distinct export. An identical export returns the same receipt; an edit creates a new snapshot. Review exports also rebuild the [human review ledger](evaluation/human/README.md) and compare the latest explicit preference with any prediction sealed for those exact images.

The server processes an export on arrival and retries pending imports at startup. The project’s agent checks the inbox at the start of work and before handoff. Use `.venv/bin/python project_exports.py pending` to see unhandled items. The **handled** receipt records what the project did with each one. A finished review is available to the next engineering session without uploading a file to chat.
