# Drawer and critic chains

Open the [local sequence gallery](http://127.0.0.1:8765/refinements.html). Click a figure to enlarge it, or open a revision to continue from its exact scene. The critic’s advice is attached to the figure it saw. “Review or continue” opens the last automated stage. A reader can assess the advice, compare the chain with its draft, or give a private follow-up by voice or text. Export all chains saves each room (including human branches, votes, critic evidence and automated assessment) through the project intake.

## First matched experiment

Two development prompts from the 100-prompt bank cover L-BFGS and red-black trees. The first is a mechanism description. The second is brief and leaves the example and visual approach to the drawer. Each topic has one Luna seed and one Terra seed. The same drawer's chains start from identical PNGs and commands. Each chain gets independent revisions, with at most two critiques and edits. A critic sees only the question and current pixels. The drawer receives the pinned question, its scene, the image, its own edit history and the critic's suggestion. It can decline incorrect advice. A finish decision, unchanged pixels, or an unresolved failure stops the chain. Requested retries are separate attempts.

Baseline arms cross a Luna drawer with Luna and Terra critics, and a Terra drawer with a Luna critic. The follow-up Luna/Luna arm reuses the same seeds. It changes critique guidance, edit guidance and the drawer's ability to expose intermediate weights on computed curvature plots together. It measures the combined intervention. Its transfer test on trees uses the same instructions.

Sol saw each changed draft/endpoint pair once, with the original prompt, anonymous figures and counterbalanced order. Identical pixels and missing revisions have separate outcomes. Two further Terra readings compare edits 1 and 2 of the revised Luna/Luna L-BFGS chain in opposite orders. All of these model choices remain separate from human decisions. The arms share seeds, the sample contains only two topics and each cell has one chain.

## Reproduce or extend

The default chain now runs the red-black-tree task. Reproduce the original two-family study by naming the L-BFGS challenge explicitly:

```sh
.venv/bin/python evaluation/refinement/chains.py luna terra --topics lbfgs red-black-tree
.venv/bin/python evaluation/refinement/chains.py luna luna --protocol verified --topics lbfgs red-black-tree
```

Saved stages are reused. A new development topic creates a fresh seed if needed. Use separate processes for different arms once their shared seed exists. A single explicit `--retry` permits one further attempt per unsuccessful critic or drawer stage. Immutable source records contain the actual request, response or error, model usage where returned, and time. Displayed images, previous-stage hashes and reviewer identities are in each chain manifest. The offline layout replay is a separate branch from the first L-BFGS edit. Frozen automated comparisons use the originally displayed PNGs.
