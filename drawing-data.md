Helpers for reporting data:

Use fig.legend([left,top,width,height],[[shape,label,color],...],{columns,size:16}) for a visual key in its own row. Shapes are dot, ring, diamond, line, tick or arrow. It shows the mark beside a fitted label. Use fig.symbol(point2d,shape,color,radius) or p.symbol(point3d,shape,color,radius) to repeat the same marks in the figure. Use p.motion(start3d,end3d,{color,radius}) for a visible move with an open origin and a tip that clears the final mark. Use p.triad([left,top,size]) to keep the axis letters and arms inside a reserved square, at least 50 units wide.

Use f.step([[x,y],...],color,{where:"post",width:3}) and f.stepBand([[x,lower,upper],...],fill,{where:"post"}) for a held value or interval that changes at each event. For cell centers use where:"mid" to change halfway between centers. Use f.guide(a,b,color) in data coordinates or fig.guide(a,b,color) in canvas coordinates for a dashed reference with clearance for labels.

Use fig.mirrorBars(rect,{rows,left,right,labels:["Left","Right"],rowLabel,valueLabel,focus:[]}) for two nonnegative series mirrored across a shared row-label lane. Pass the arrays as supplied. Numeric labels increase bottom to top. String labels, or order:"input", use the supplied order bottom to top. Focus and p.at(rowIndex,value,"left"|"right") use original row indices. The helper shares one magnitude scale and gives emphasized labels priority over nearby ticks.

For a regular scalar grid, use fig.heatmap(rect,{columns,rows,values,divisor,range,palette,legend,title,xLabel,yLabel}). Columns and rows are ascending bin centers, values is row-major from the lowest y, and divisor defaults to 1. range is the numeric color interval. Optional x and y limits align the heatmap with another plot and crop partial edge bins. Palette defaults to magma. It renders one continuous grid plus the legend and returns the axes mapping p.at(x,y) for data-linked labels. Use fig.callout(p.at(x,y),label,color) for a peak or landmark.

For a measured gap in a custom plot, f.gap([2,3],[2,5],"Margin",colors.teal.ink) shows and returns 2. It draws the ties, bracket and label from the same data points, which must share x or y.
