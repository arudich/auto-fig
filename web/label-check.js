// Measure vector label boxes with the browser fonts used to display the figure.
function viewportBounds(svg, root) {
  if (svg === root) return root.getBoundingClientRect();
  const parent = viewportBounds(svg.ownerSVGElement, root);
  // Gecko omits an inner <svg>'s own x, y and viewBox from its screen
  // matrix. A child graphics element sees the viewport's full transform.
  const probe = document.createElementNS(root.namespaceURI, 'g');
  svg.append(probe);
  let map;
  try { map = probe.getScreenCTM(); }
  finally { probe.remove(); }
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

function geometryRisk(root, labels) {
  const risks=new Map();
  const cropped=[];
  const frames=new Map();
  const shapes=[...root.querySelectorAll('line,polyline,polygon,path')]
    .filter(node=>!node.closest('defs') && node.hasAttribute('stroke'))
    .slice(0,160);
  for(const shape of shapes){
    const style=getComputedStyle(shape);
    const rgb=style.stroke.match(/[\d.]+/g)?.map(Number);
    if(!rgb || rgb.slice(0,3).every(value=>value>168) || parseFloat(style.strokeWidth)<1.2 ||
       Number(style.opacity)*Number(style.strokeOpacity)<.6)continue;
    const map=shape.getScreenCTM(), distance=shape.getTotalLength();
    if(!map || !Number.isFinite(distance) || distance<18)continue;
    const bounds=shape.getBoundingClientRect();
    const parent=shape.ownerSVGElement;
    if(!frames.has(parent))frames.set(parent,viewportBounds(parent,root));
    const frame=frames.get(parent);
    if(bounds.left<frame.left-2 || bounds.right>frame.right+2 ||
       bounds.top<frame.top-2 || bounds.bottom>frame.bottom+2)cropped.push(shape.localName);
    const close=labels.filter(({box})=>bounds.left<=box.right && bounds.right>=box.left
                                         && bounds.top<=box.bottom && bounds.bottom>=box.top);
    if(!close.length)continue;
    const count=Math.min(160,Math.ceil(distance/5));
    const points=Array.from({length:count+1},(_,i)=>
      shape.getPointAtLength(distance*i/count).matrixTransform(map));
    for(const {text,box} of close){
      if(risks.has(text))continue;
      const mx=Math.min(4,box.width*.12), my=Math.max(3,box.height*.25);
      const crosses=points.filter(p=>p.x>box.left+mx && p.x<box.right-mx &&
                                     p.y>box.top+my && p.y<box.bottom-my).length>=2;
      if(crosses)risks.set(text,shape.localName);
    }
  }
  return {
    strokeLabelRisks:[...risks].map(([text,primitive])=>({text,primitive})),
    croppedGeometryCount:cropped.length,
    croppedGeometry:cropped.slice(0,20)
  };
}

function coveredLabels(root, labels) {
  const covers = [...root.querySelectorAll('rect,image')].filter(node=>{
    if(node.closest('defs,clipPath'))return false;
    const box=node.getBoundingClientRect();
    if(box.width<120 || box.height<40)return false;
    const style=getComputedStyle(node);
    return Number(style.opacity)>=.95 &&
      (node.localName==='image'||(style.fill!=='none' && Number(style.fillOpacity)>=.95));
  }).map(node=>({node,box:node.getBoundingClientRect()}));
  return labels.filter(label=>covers.some(({node,box})=>{
    if(node.ownerSVGElement!==label.viewport||
       !(label.node.compareDocumentPosition(node)&Node.DOCUMENT_POSITION_FOLLOWING))return false;
    const width = Math.min(label.box.right,box.right)-Math.max(label.box.left,box.left);
    const height = Math.min(label.box.bottom,box.bottom)-Math.max(label.box.top,box.top);
    return width>.65*label.box.width && height>.22*label.box.height;
  })).map(label=>label.text);
}

export function measureLabels(entries, {strokes=false}={}) {
  const panels = [];
  for (const [spec, art] of entries) {
    if (!['vector','state-rows','frames','composition'].includes(spec.kind)) continue;
    const root = new DOMParser().parseFromString(art, 'image/svg+xml').documentElement;
    root.style.cssText = 'position:fixed;left:0;top:0;visibility:hidden';
    document.body.append(root);
    try {
      const frames = new Map();
      const labels = [...root.querySelectorAll('text, g[role="img"][aria-label]')].map(node => ({
        node,
        text: node.getAttribute('aria-label') || node.textContent,
        box: node.getBoundingClientRect(),
        viewport: node.ownerSVGElement
      })).filter(label => label.text.trim() && label.box.width && label.box.height);
      const panel = {id:spec.id, labelCount:labels.length, clipped:[], overlaps:[], overlapCount:0};
      panel.covered=coveredLabels(root,labels);
      // A value the program failed to compute, printed where a number belongs.
      panel.broken=labels.map(label=>label.text).filter(text=>/NaN\s*[%°\d]|\d\s*NaN\b|\[object Object\]|\bundefined\s*%/.test(text));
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
      if(strokes)Object.assign(panel,geometryRisk(root,labels));
    } finally { root.remove(); }
  }
  return panels;
}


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
  if (panel.covered.length) problems.push(quoted(panel.covered[0]) + ' is covered by later artwork');
  if (panel.broken.length) problems.push(quoted(panel.broken[0]) + ' prints a value that was not computed');
  if (problems.length)
    throw Error('Label layout: ' + problems.join('. ') + '.');
}
