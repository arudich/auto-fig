Drawing calls:
- fig.text(x,y,label,size,color,anchor) centers the label vertically on y. anchor is "start", "middle" or "end".
- fig.line([x,y],[x,y],color,width) and fig.arrow([x,y],[x,y],color).
- fig.circle(x,y,r,color) draws a filled disc.
- fig.path(points,stroke,fill,width) draws an open line through the points when fill is "none" and a closed polygon otherwise.
- fig.rect({x,y,width,height,fill,stroke,rx}).
- draw(tag,attrs,label) emits one literal SVG shape: path, polygon, polyline, rect, circle, ellipse, line or text.

Compute every coordinate yourself, including any axes, ticks, keys and label positions. Keep each label inside the canvas and clear of other labels and marks.
