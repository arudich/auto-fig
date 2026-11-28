// Measure exported vector label boxes in the same browser used for PNG composition.
function measureLabels(entries) {
  const panels = [];
  for (const [spec, art] of entries) {
    if (spec.kind !== 'vector') continue;
    const root = new DOMParser().parseFromString(art, 'image/svg+xml').documentElement;
    root.style.cssText = 'position:fixed;left:0;top:0;visibility:hidden';
    document.body.append(root);
    try {
      const frame = root.getBoundingClientRect();
      const labels = [...root.querySelectorAll('text')].map(node => ({
        text: node.textContent, box: node.getBoundingClientRect()
      })).filter(label => label.text.trim() && label.box.width && label.box.height);
      const panel = {id:spec.id, labelCount:labels.length, clipped:[], overlaps:[], overlapCount:0};
      panels.push(panel);
      for (const {text,box} of labels) {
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
          if (height<=1 || width<=1 || share<0.20) continue;
          panel.overlapCount++;
          if (panel.overlaps.length<20) panel.overlaps.push([labels[i].text,labels[j].text]);
        }
      }
    } finally { root.remove(); }
  }
  return panels;
}
