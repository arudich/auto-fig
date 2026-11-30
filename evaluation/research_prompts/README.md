# Research Questions for Different Readers

This development bank has 36 prompts across 12 algorithm families. Each family has an overview, a practitioner question, and an expert question. The reader states what they already understand, where they are stuck, or what assumption they want checked. Advancing a level can change the question the figure needs to answer. Keep the three prompts together when selecting families for later experiments.

- **Overview** starts from an idea the reader can already use and explains the missing mechanism through a concrete example.
- **Practitioner** starts from code or a workflow. Show which operations, data, or dependencies change and what that costs.
- **Expert** starts from a specific claim, invariant, numerical example, or paper result. Resolve the claim before choosing the figure. A research poster can connect a worked example, the implementation change, and the scope of the published evidence.

| Family | Visual Evidence to Look For |
| --- | --- |
| Structured L-BFGS | Search directions, curvature pairs, and the seed solve inside the recursion |
| Elkan k-means | Distance bounds before and after a center moves |
| FlashAttention | A tile’s softmax state and the corresponding memory traffic |
| Radix heaps in Dijkstra | Candidate buckets organized around the last extracted key |
| Parallel Morton-code BVH | Object locations, key ranges, and the tree built from them |
| Modified split-radix FFT | Work inside the combine step and the restored output scale |
| Pipelined conjugate gradient | Dependency lanes around a nonblocking reduction |
| TimSort galloping | Probe positions, a copied prefix, and the tie boundary |
| Vose alias sampling | Probability mass conserved across equal-width columns |
| Square-root Kalman filtering | Stacked QR blocks and the covariance ellipse they imply |
| Union-find path halving | Parent pointers and exact array writes |
| Gustavson sparse multiplication | A sparse accumulator before and after contributions meet |

## Run and Grade

In [Model Comparison](http://127.0.0.1:8768/compare.html), search for **Research** or the algorithm name. Each choice puts one question in the shared prompt field. The three reader prompts are separate conversations.

[Read the prompt bank](prompts.json) or use the existing benchmark runner with its `--prompts` argument.

```sh
.venv/bin/python evaluation/engineering/pilot.py --model sol --condition current \
  --prompts evaluation/research_prompts/prompts.json \
  --out evaluation/research_prompts/runs research-lbfgs-seed-expert
```

The drawer receives the question text. The `criterion` field is for grading. [Primary sources](evidence.json) give the paper, location, and scope for each technique. If testing access to papers, record the excerpts actually supplied in a separate condition. A citation in a question does not give the model the source text. Treat the small numerical examples in these prompts as worked examples unless the question names a paper result.

When grading, check whether the figure starts from what the reader already knows, answers the question they actually asked, and shows the relationship that supports its answer. For example, the L-BFGS expert prompt puts two positive-definite matrices on one path. The figure should demonstrate what that composition does to the given gradient, then distinguish it from the published use of a seed inside the recursion. The cited registration experiments support the latter technique under their tested conditions. [Structured L-BFGS paper, §5.1](https://arxiv.org/pdf/2310.07296v7)

This bank is separate from the frozen engineering split. It is intended for development, including families that overlap with past work. A sibling reader prompt is an adaptation check within a family. Reserve separate families for any future test of generalization.
