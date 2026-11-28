# How L-BFGS Learns a Search Direction

[Open the reference PNG](lbfgs.png). This is a personally drawn candidate for the L-BFGS stretch case. The reference and its derivatives belong to the same exposed development family. A slide-ready decision on these exact pixels qualifies it as a golden example.

The two changes in slope come from the same quadratic as the final contours. Both stored moves have unit length. The starting inverse model is scaled once using the newest pair, then held fixed across the three endpoint comparisons. Those endpoints represent full trial steps before a line search. They demonstrate this example’s geometry. Actual L-BFGS iterates can use different step lengths.

The inverse update satisfies the latest secant equation. Writing its right factor as a projection makes the two loops easier to see. In the drawing, the input is already the negative gradient, so the final output points in the search direction. The two-loop calculation and separately constructed dense update agree to floating-point precision. [Liu and Nocedal, *On the Limited Memory BFGS Method for Large Scale Optimization*](https://users.iems.northwestern.edu/~nocedal/PDFfiles/limited-memory.pdf).

From the repository root, run `.venv/bin/python examples/lbfgs/draw.py` to reproduce the PNG and editable scene. Run it with `--register` to review the existing files without rerendering. The room ID incorporates the PNG digest so a later drawing receives its own decision.
