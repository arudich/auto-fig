# How L-BFGS Learns a Search Direction

[Open the reference PNG](lbfgs.png). This is a personally drawn candidate for the L-BFGS stretch case. The reference and its derivatives belong to the same exposed development family. A slide-ready decision on these exact pixels qualifies it as a golden example.

The opening compares two trial steps from the same location on one quadratic. One scales the downhill gradient, and the other uses two earlier measurements of how the gradient changed. Both arrows show the full step before a line search. The remaining panels trace the latter arrow back to those measurements. The forward and return rows each use a common scale within their own units.

One rightward move supplies a particularly simple illustration. Two copies of its diagonal gradient change account for all of the new gradient's horizontal component. What remains points vertically. The previous estimate supplies a step for this remainder, and the BFGS correction enforces symmetry before the measured contribution is added back. The earlier move and its gradient change provide the previous estimate together with the scalar base model.

The inverse update satisfies the latest secant equation. Writing its right factor as a projection makes the two loops easier to see. In the drawing, the input is already the negative gradient, so the final output points in the search direction. The two-loop calculation and separately constructed dense update agree to floating-point precision. [Liu and Nocedal, *On the Limited Memory BFGS Method for Large Scale Optimization*](https://users.iems.northwestern.edu/~nocedal/PDFfiles/limited-memory.pdf).

From the repository root, run `.venv/bin/python examples/lbfgs/draw.py` to reproduce the PNG and editable scene. Run it with `--register` to review the existing files without rerendering. The room ID incorporates the PNG digest so a later drawing receives its own decision.
