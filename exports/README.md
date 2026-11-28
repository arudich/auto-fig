# Shared Exports

The local app saves review JSON, model comparisons, transcript runs, PNGs and SVGs in this folder. New snapshots have content-based names. The [index](index.json) tracks automatic intake separately from project follow-up. Each handled item has a dated note describing its use.

Review exports are consumed immediately by the [human review ledger](../evaluation/human/README.md). The raw snapshot retains every event, including corrected grades. The project agent checks remaining work with `.venv/bin/python project_exports.py pending`.
