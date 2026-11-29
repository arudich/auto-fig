// Measure vector label boxes with the browser fonts used to display the figure.
function viewportBounds(svg, root) {
  if (svg === root) return root.getBoundingClientRect();
  const parent = viewportBounds(svg.ownerSVGElement, root);
  const map = svg.getScreenCTM();
  if (!map) return parent;
  // A nested SVG's element box can include child geometry outside its clip.
  // Map the declared viewport instead of using the nested element's box.
  const view = svg.viewBox.baseVal;
  const [x,y,width,height] = view.width && view.height
    ? [view.x,view.y,view.width,view.height]
    : [0,0,svg.width.baseVal.value,svg.height.baseVal.value];
  const corners = [[x,y],[x+width,y],[x,y+height],[x+width,y+height]]
    .map(([a,b]) => new DOMPoint(a,b).matrixTransform(map));
  return {
    left: Math.max(parent.left, Math.min(...corners.map(p=>p.x))),
    right: Math.min(parent.right, Math.max(...corners.map(p=>p.x))),
    top: Math.max(parent.top, Math.min(...corners.map(p=>p.y))),
    bottom: Math.min(parent.bottom, Math.max(...corners.map(p=>p.y)))
  };
}

export function measureLabels(entries) {
  const panels = [];
  for (const [spec, art] of entries) {
    if (!['vector','state-rows','frames','composition'].includes(spec.kind)) continue;
    const root = new DOMParser().parseFromString(art, 'image/svg+xml').documentElement;
    root.style.cssText = 'position:fixed;left:0;top:0;visibility:hidden';
    document.body.append(root);
    try {
      const frames = new Map();
      const labels = [...root.querySelectorAll('text, g[role="img"][aria-label]')].map(node => ({
        text: node.getAttribute('aria-label') || node.textContent,
        box: node.getBoundingClientRect(),
        viewport: node.ownerSVGElement
      })).filter(label => label.text.trim() && label.box.width && label.box.height);
      const panel = {id:spec.id, labelCount:labels.length, clipped:[], overlaps:[], overlapCount:0};
      panels.push(panel);
      for (const {text,box,viewport} of labels) {
        if (!frames.has(viewport)) frames.set(viewport,viewportBounds(viewport,root));
        const frame=frames.get(viewport);
        if (box.left < frame.left-1 || box.right > frame.right+1 ||
            box.top < frame.top-1 || box.bottom > frame.bottom+1) panel.clipped.push(text);
      }
      labels.sort((a,b) => a.box.left-b.box.left);
      for (let i=0; i<labels.length; ++i) {
        const a=labels[i].box;
        for (let j=i+1; j<labels.length && labels[j].box.left<a.right; ++j) {
          const b=labels[j].box;
          const width=Math.min(a.right,b.right)-Math.max(a.left,b.left);
          const height=Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top);
          const share=width*height/Math.min(a.width*a.height,b.width*b.height);
          // Two long captions can collide across a gutter while sharing a
          // small fraction of their total area. Count a readable-width join
          // when the lines occupy the same vertical band.
          const sameLine = width > 10 && height > .55*Math.min(a.height,b.height);
          if (height<=1 || width<=1 || (share<0.20 && !sameLine)) continue;
          panel.overlapCount++;
          if (panel.overlaps.length<20) panel.overlaps.push([labels[i].text,labels[j].text]);
        }
      }
    } finally { root.remove(); }
  }
  return panels;
}


// Stop a new drawing at the first unreadable panel and let the stream caller
// retain any earlier valid commands. Previously saved figures remain readable.
export function checkPanelLayout(spec, art) {
  if (spec.op !== 'panel' || !['vector','state-rows','frames','composition'].includes(spec.kind) || !art) return;
  const [panel] = measureLabels([[spec, art]]);
  const quoted = text => '“' + text.trim().slice(0, 90) + '”';
  const problems = [];
  if (panel.overlaps.length) {
    const [a, b] = panel.overlaps[0].map(quoted);
    problems.push(a + ' overlaps ' + b);
  }
  if (panel.clipped.length) problems.push(quoted(panel.clipped[0]) + ' runs outside the panel');
  if (problems.length)
    throw Error('Label layout: ' + problems.join('. ') + '. Move or shorten the labels and draw again.');
}
