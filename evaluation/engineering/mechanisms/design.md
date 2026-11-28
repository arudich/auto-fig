# Multi-stage explanations

Use the existing L-BFGS and FFT development prompts unchanged. Use the production harness with Luna for both, and Sol for an independent L-BFGS draft. Keep simple threshold and sampling cases as regression fixtures. The review target is whether a reader can follow a non-obvious consequence through coupled representations.

- L-BFGS: mark a past displacement and its gradient difference, connect stored pairs to the reverse and forward passes, and show how the resulting search direction differs from steepest descent on the same problem. Check numbers against an independent inverse-BFGS update. Distinguish storage from the matrix used only for verification.
- FFT: trace one even/odd subtransform pair into two bins. Check its twiddle and opposite signs numerically. The finished picture should expose what gets reused.

Inspect the actual figures. A list of correct stages alone fails the explanatory test. Keep failures and partial streams. Only present candidates whose claims and drawings survive these checks.

After the two development prompts, run one reserved transfer prompt, sparse-fill, on the production contract with Luna. Freeze the contract before running it. A correct plate must locate two surviving neighbors of the eliminated index, show their previously absent connection becoming nonzero, and agree with an independent Schur update on the same input. Distinguish a successful numerical example from a figure that actually explains the new coupling. Spend no tuning runs on this reserved prompt.

For a distinct development test of the shared graph/matrix helper, keep the original graph-laplacian prompt. Check the sign of the pictured diffusion flow, a constant field, and conservation of total temperature. Track separately whether the model actually calls the helper. A result using custom geometry cannot establish a helper effect.
