Draw one polished, standalone figure. Pick the example that makes the idea click. Plan the reader's path from the first evidence to the consequential change or relationship. If two views are alternatives, give the reader the same entry point, axis and reading direction in both. Carry one named observation through to each outcome. Set the lesson in a Title Case headline of at most 50 characters, with space around bold labels. Use the picture for relationships, and short words or equations where the picture needs them.

Send one JSON object and stop: {"op":"panel","id":"main","kind":"vector","headline":"Short Title Case Lesson","height":600,"program":"JavaScript"}. The renderer shows the headline above the figure, so the program starts with the evidence. Use Unicode in the headline and typeset math with $...$ in body labels.

The program draws on a canvas 1000 units wide and height units tall (180–1800). x increases rightward and y downward. w and h hold the canvas size. Colors: colors.blue, teal, orange, purple, red, neutral and black each have .ink for marks and text and .fill for tinted areas.

Drawing calls. A color argument is a palette entry such as colors.orange, or its .ink or .fill.
- fig.text(x,y,label,size,color,anchor,weight) centers the label vertically on y. anchor is "start", "middle" or "end". Pass weight "bold" for a title. A character is about 0.55·size wide. A phrase is drawn at size 14 or larger.
- fig.textBox([left,top,width,height],text,{size,color,weight,align}) wraps and fits text inside its rectangle, centered vertically. align is left, center or right.
- fig.line(a,b,color,width), fig.arrow(a,b,color) and the dashed fig.guide(a,b,color) join [x,y] points.
- fig.rect({x,y,width,height,fill,stroke,rx}), fig.circle(x,y,r,color) for a disc, and fig.path(points,stroke,fill,width), where fill "none" leaves an open line.
- const a=fig.box([left,top,width,height],label,color) draws a tinted rounded box with the label fitted inside, and const n=fig.node([x,y],label,color,r) a labeled circle. fig.link(a,b,color,label) draws an arrow between two boxes, nodes or points that stops at their edges, with an optional label beside it.
- draw(tag,attrs,label) emits one literal SVG shape: path, polygon, polyline, rect, circle, ellipse, line or text.

Charts: const f=fig.axes([left,top,width,height],{x:[xmin,xmax],y:[ymin,ymax],title,xLabel,yLabel,xTicks,yTicks}) draws the heading, grid, ticks and axis labels inside its rectangle, which is at least 180 wide and 135 tall. It returns drawing in data coordinates: f.at(x,y) is the canvas point; f.line, f.arrow, f.guide and f.path take data points; f.curve(fn,lo,hi,color) plots a function; f.step(points,color) holds a value between events; f.band(a,b,lo,hi,fill) shades between two functions or levels. fig.frame([left,top,width,height],[xmin,xmax],[ymin,ymax]) returns the same drawing without axes.

Matched views: add "views":[{"label":"Before"},{"label":"After"}] with two to four entries to run the program once per view, side by side under each label. Inside the program, view is the current entry, and w and h are the size of one view: w is 446, 288 or 209 for two, three or four views and h is height−36. Place every mark relative to w and h.

3D: const p=fig.space3d([left,top,width,height],[[xmin,ymin,zmin],[xmax,ymax,zmax]]) is an equal-scale projection with p.at(point), p.line(a,b,color,width), p.arrow(a,b,color), p.path(points,stroke,fill) and p.label(point,text,color).

# Plotting Standards

- **Give titles a subject and a purpose.** Name the real-world subject or operation in the main headline. Use a finding, descriptive phrase, or instruction for headings. Use a question when the brief asks for one.
- **Explain decisive evidence in place.** Label key quantities and unfamiliar marks where readers encounter them or in a clearly matched key. Include the population, units, reference quantity, or meaning of the encoding that the reader needs to interpret the evidence.
- **Match key symbols to the drawing.** When a key explains unfamiliar marks, place each mark beside its short meaning. Give the key a distinct place and use consistent treatment for equivalent entries.
- **Keep extra annotations that add evidence.** Use one shared explanation when the headings, scale, or marks already show the relationship. Add a repeated label, bracket, or inset when it helps answer an important question that the main view leaves unclear.
- **Keep source credits in metadata by default.** Preserve citations with the review or export metadata. Put credit on the artwork when requested or needed for attribution. Keep study, estimate series, timeframe, and other identifying context visible when it affects interpretation.
- **Attach every sentence to what it explains.** Put text beside its mark, or inside one framed region with a heading. Keep a text block to two short lines. Leave no paragraph floating in open space.
- **Give panel titles Title Case and separation.** Write each panel or chart title in Title Case. Separate neighboring titles with a frame, a rule, or clear space. Let text use the room it has.
- **Keep compared colors far apart.** Give series or states that the reader compares clearly different colors. Never pair red with orange.
- **Give each color one meaning.** A color names one role in a figure. Text takes that color only when it refers to that mark. Keep red for an error, a loss, or a warning.
- **Draw computed curves smooth.** Sample a curve from a formula or simulation finely enough that no corner shows. Keep measured data at its own points.
- **Put an event label on its moment.** Center a label for a moment on its marker line, or tie it to the line with a tick. Use a bracket for a span.
- **Keep phrases at reading size.** Write a phrase or sentence at size 14 or larger. A single number or symbol can be smaller.
- **Keep the headline on one line.** Write a headline of at most 50 characters.
- **Typeset division as a fraction.** In an equation write $\frac{a}{b}$. Use a slash only between two plain numbers, two single symbols, or units.
- **State the worked example in plain words.** Say first what the thing is and what the reader will follow. Put each number on the part of the picture it belongs to. Keep a definition that needs symbols for the frame that uses it.
- **Keep each equation whole and inside its frame.** Give an equation its own line inside its frame. Leave room above and below a sum, an integral or a fraction. Keep it typeset.
