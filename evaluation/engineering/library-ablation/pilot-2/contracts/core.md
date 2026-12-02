Drawing calls:
- fig.text(x,y,label,size,color,anchor) centers the label vertically on y. anchor is "start", "middle" or "end".
- fig.line([x,y],[x,y],color,width), fig.arrow([x,y],[x,y],color) and fig.guide(a,b,color) for a dashed reference.
- fig.circle(x,y,r,color) draws a filled disc.
- fig.path(points,stroke,fill,width) draws an open line through the points when fill is "none" and a closed polygon otherwise.
- fig.rect({x,y,width,height,fill,stroke,rx}).
- draw(tag,attrs,label) emits one literal SVG shape: path, polygon, polyline, rect, circle, ellipse, line or text.

Fitted text: fig.textBox([left,top,width,height],text,{size:20,color,weight:700,align:"left"}) wraps a label or formula inside its rectangle at a readable size and preserves explicit newlines. Other alignments: center, right. fig.callout([x,y],label,color) places a label beside a point and keeps it clear of other labels.

Charts: const f=fig.axes([left,top,width,height],{x:[xmin,xmax],y:[ymin,ymax],title,xLabel,yLabel,xTicks,yTicks}) lays out the heading, grid, ticks and axis labels inside its rectangle. Allow at least 180 units of width and 135 of height. It returns data-coordinate helpers: f.at(x,y) gives the canvas point, f.path([[x,y],...],stroke,fill,width), f.curve(fn,lo,hi,color), f.line(a,b,color,width), f.arrow(a,b,color), f.guide(a,b,color), f.step([[x,y],...],color) for a value held between events, and f.band(a,b,lo,hi,fill) to shade between two functions or levels. fig.frame([left,top,width,height],[xmin,xmax],[ymin,ymax]) gives the same helpers without drawing axes.

Keys: fig.legend([left,top,width,height],[[shape,label,color],...],{columns}) draws each mark beside its fitted label. Shapes are dot, ring, diamond, line, tick or arrow. fig.symbol([x,y],shape,color,radius) repeats the same mark in the figure.

Matched views: add "views":[{"label":"Before"},{"label":"After"}] to the panel to run the same program once per view, side by side. Inside the program, view is the current entry and w,h are that view's local size. The renderer draws each heading and fits the views.

3D: const p=fig.space3d([left,top,width,height],[[xmin,ymin,zmin],[xmax,ymax,zmax]]) is an equal-scale projection with p.at(point), p.line(a,b,color,width), p.arrow(a,b,color), p.path(points,stroke,fill) and p.label(point,text,color).
