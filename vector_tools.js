// Helpers for QuickJS drawing programs. Coordinates in frame methods use data units.
const fig = (() => {
  const ink = '#263445';
  function text(x, y, content, size = 18, color = ink, anchor = 'middle') {
    draw('text', {x, y, fill: color, 'font-size': size, 'font-weight': 600,
      'text-anchor': anchor, 'dominant-baseline': 'middle'}, content);
  }
  function line(a, b, color = ink, width = 2) {
    draw('line', {x1: a[0], y1: a[1], x2: b[0], y2: b[1], stroke: color, 'stroke-width': width});
  }
  function arrow(a, b, color = ink) {
    const dx=b[0]-a[0], dy=b[1]-a[1], length=Math.hypot(dx,dy);
    if (!length) return;
    const size=Math.min(10,length*.36), u=dx/length, v=dy/length;
    line(a,b,color,3);
    const base=[b[0]-size*u,b[1]-size*v];
    const points=[b,[base[0]-size*.48*v,base[1]+size*.48*u],
                     [base[0]+size*.48*v,base[1]-size*.48*u]];
    draw('polygon',{points:points.map(p=>p.join(',')).join(' '),fill:color});
  }
  function circle(x,y,r,color=ink){
    draw('circle',{cx:x,cy:y,r,fill:color});
  }
  function frame([left, top, width, height], [xmin, xmax], [ymin, ymax]) {
    if (!(width > 0 && height > 0 && xmax > xmin && ymax > ymin))
      throw Error('frame needs positive dimensions and increasing limits');
    const at = (x, y) => [left + width * (x-xmin)/(xmax-xmin), top + height * (ymax-y)/(ymax-ymin)];
    function path(points, color = ink, fill = 'none', weight = 3) {
      draw(fill === 'none' ? 'polyline' : 'polygon', {
        points: points.map(p => at(...p).map(n => n.toFixed(2)).join(',')).join(' '),
        fill, stroke: color, 'stroke-width': weight, 'stroke-linejoin': 'round'});
    }
    function curve(fn, lo, hi, color = ink, fillTo) {
      const points = Array.from({length: 513}, (_, i) => fn(lo+(hi-lo)*i/512));
      if (fillTo !== undefined) {
        const area = [[points[0][0], fillTo], ...points, [points[512][0], fillTo]];
        path(area, 'none', color, 0);
      }
      path(points, color);
    }
    return {at,path,curve,
      line: (from,to,color,width) => line(at(...from),at(...to),color,width),
      arrow: (from,to,color) => arrow(at(...from),at(...to),color)};
  }
  function grid([left, top, width, height], rows, columns) {
    if (!(width > 0 && height > 0 && Number.isInteger(rows) && rows > 0 &&
          Number.isInteger(columns) && columns > 0)) throw Error('Invalid grid size');
    return {cell(row,col,label,fill='#d9e8fa',span=1) {
      if (![row,col,span].every(Number.isInteger) || row<0 || row>=rows || col<0 ||
          span<1 || col+span>columns) throw Error('Cell outside grid');
      const x=left+col*width/columns, y=top+row*height/rows;
      const w=span*width/columns, h=height/rows;
      draw('rect',{x:x+1,y:y+1,width:Math.max(0,w-2),height:Math.max(0,h-2),rx:3,fill});
      if (label !== '' && label != null) text(x+w/2,y+h/2,label,Math.min(19,h*.65));
    }};
  }
  return {frame,grid,text,line,arrow,circle};
})();
