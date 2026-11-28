# Working in Auto Fig

Commit completed work at natural, verified checkpoints. Keep each commit focused on one change and stage the files that belong to it. The user's personal notes live in `Todos.md` and stay outside version control.

Use Sol through Auto Fig’s drawing harness for visual experiment reports. Publish every recorded attempt, including failures and offline replays, in the run atlas.

Lead project handoffs with a Sol-authored figure that opens directly from the reply. Show the goal, measured progress on a named sample, the decision it supports, and the next experiment. When asking about slide quality, show the actual candidate figures. Record agent grades and the user's slide-acceptance labels separately. Own correctness checks, routine grading, and engineering decisions. Continue worthwhile, authorized work across batch boundaries. Say exactly why control is returning and what, if anything, requires the user’s judgment.

A reader’s answer closes that review. Record it and resume the next engineering experiment in the same turn. Use progress updates for routine checkpoints. When a new reader decision is needed, identify the exact figure, the question only the reader can answer, and how the answer will change the drawing guidance.

For each new figure review, import the human turn with `evaluation/human/capture.py`. Snapshot its displayed PNG before overwriting the working image. Record separately what the reader understood, what they wanted changed, and any explicit preference or acceptance, each with a verbatim source span or a Studio selection ID. Update the review triage and rebuild `evaluation/human/ledger.py`. Keep historical previews, crops, and renderer replays distinguishable. Use the original human judgments only after blind reviewer responses are saved.

Prioritize new evaluations that connect several mathematical or algorithmic ideas in one worked example. Keep simple tasks as regression fixtures. Verify that the figure exposes a consequential relationship the reader would otherwise have to reconstruct.

Write each reader question for someone first opening the handoff. Give the original task in plain language, name the figure and where to look, and say what answer will change. For a causal explanation, identify what changes, what stays fixed, and the specific visible effect. Keep internal rubric labels out of reader questions.

Before drafting a revision prompt or asking for a preference, state the original reader question and identify where each candidate shows the relationship needed to answer it. Vary the evidence or presentation while keeping that question fixed. Give a follow-up investigation with a different primary question its own experiment. If the editor already changed the question, record the comparison as out of scope and keep any specific reader observations separately.

At the start of project work and before a handoff, run `.venv/bin/python project_exports.py pending`. The local app files shared artifacts under `exports/` and automatically imports review-room events into the human ledger. Inspect new items without waiting for the user to send a path. Record how each item was used, with `.venv/bin/python project_exports.py handled ID "outcome or evidence path"`. A successful import is separate from completed engineering follow-up. Use the exported event IDs, latest decisions and image hashes when interpreting corrections.
