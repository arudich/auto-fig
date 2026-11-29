// Helpers for QuickJS drawing programs. Coordinates in frame methods use data units.
const fig = (() => {
  const ink = '#263445';
  function text(x, y, content, size = 18, color = ink, anchor = 'middle') {
    draw('text', {x, y, fill: color, 'font-size': size, 'font-weight': 600,
      'text-anchor': anchor, 'dominant-baseline': 'middle'}, content);
  }
  function textBox([x, y, width, height], content, {
    size = 19, minSize = 15, weight = 600, color = ink, align = 'left'
  } = {}) {
    draw('textBox', {x, y, width, height, size, minSize, weight, color, align}, content);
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
  function rect(attributes) {
    draw('rect',attributes);
  }
  function path(points, color = ink, fill = 'none', weight = 3) {
    if (typeof fill === 'number') {
      weight = fill;
      fill = 'none';
    }
    draw(fill === 'none' ? 'polyline' : 'polygon', {
      points: points.map(p => p.map(n => n.toFixed(2)).join(',')).join(' '),
      fill, stroke: color, 'stroke-width': weight, 'stroke-linejoin': 'round'});
  }
  function frame([left, top, width, height], xRange, yRange) {
    if (yRange===undefined && Array.isArray(xRange) && xRange.length===4)
      [xRange,yRange]=[xRange.slice(0,2),xRange.slice(2,4)];
    if (!Array.isArray(xRange) || !Array.isArray(yRange) || xRange.length!==2 || yRange.length!==2)
      throw Error('frame needs [xmin,xmax] and [ymin,ymax] or one list of all four limits');
    const [xmin,xmax]=xRange, [ymin,ymax]=yRange;
    if (![left,top,width,height,xmin,xmax,ymin,ymax,xmax-xmin,ymax-ymin].every(Number.isFinite) ||
        !(width > 0 && height > 0 && xmax > xmin && ymax > ymin))
      throw Error('frame needs positive dimensions and increasing limits');
    const at = (x, y) => [left + width * (x-xmin)/(xmax-xmin), top + height * (ymax-y)/(ymax-ymin)];
    function dataPath(points, color, fill, weight) {
      path(points.map(p => at(...p)), color, fill, weight);
    }
    function curve(fn, lo = xmin, hi = xmax, color = ink, fillTo) {
      const points = Array.from({length: 513}, (_, i) => {
        const t=lo+(hi-lo)*i/512, point=fn(t);
        return typeof point==='number' ? [t,point] : point;
      });
      if (!points.every(p=>Array.isArray(p) && p.length===2 && p.every(Number.isFinite)))
        throw Error('A curve callback returns a finite y value or a finite [x,y] pair.');
      if (fillTo !== undefined) {
        if (!Number.isFinite(fillTo)) throw Error('Use a finite fill baseline.');
        const area = [[points[0][0], fillTo], ...points, [points[512][0], fillTo]];
        dataPath(area, 'none', color, 0);
      }
      dataPath(points, color);
    }
    function band(a,b,lo = xmin,hi = xmax,fill = '#d9e8fa') {
      const read=(value,x)=>typeof value==='function'?value(x):value;
      const points=Array.from({length:513},(_,i)=>{
        const x=lo+(hi-lo)*i/512, y=read(a,x), z=read(b,x);
        if(![x,y,z].every(Number.isFinite))throw Error('Band boundaries must be finite y values.');
        return [x,Math.max(y,z),Math.min(y,z)];
      });
      dataPath([...points.map(([x,y])=>[x,y]),...points.reverse().map(([x,,y])=>[x,y])],'none',fill,0);
    }
    function gap(from, to, label = '', color = ink) {
      const point = p => Array.isArray(p) && p.length === 2 && p.every(Number.isFinite);
      if (!point(from) || !point(to)) throw Error('Give gap two points in data coordinates.');
      const [dx, dy] = from.map((n, i) => Math.abs(n - to[i]));
      if (Math.min(dx, dy) > 1e-8) throw Error('A gap measures two positions that share x or y.');
      const p = at(...from), q = at(...to);
      const value = Math.max(dx, dy);
      const vertical = dx < dy;
      const side = vertical ? 0 : 1;
      const middle = vertical ? left + width / 2 : top + height / 2;
      const offset = (p[side] + q[side]) / 2 <= middle ? 14 : -14;
      const [a, b] = [p, q].map(pair => pair.map((v, i) => v + (side === i ? offset : 0)));
      if (Math.hypot(b[0] - a[0], b[1] - a[1]) >= .5) {
        for (const [actual, lifted] of [[p, a], [q, b]]) {
          draw('line', {x1:actual[0], y1:actual[1], x2:lifted[0], y2:lifted[1], stroke:color,
                        'stroke-width':1.2, 'stroke-dasharray':'4 4'});
          line(lifted.map((n, i) => n - (i === side ? 5 : 0)),
               lifted.map((n, i) => n + (i === side ? 5 : 0)), color, 2);
        }
        line(a, b, color, 2);
      }
      const anchor = value ? a.map((n, i) => (n + b[i]) / 2) : p;
      const prefix = String(label ?? '').trim();
      const measured = String(+value.toPrecision(5));
      const caption = prefix && !Number.isFinite(Number(prefix.replace('−','-')))
        ? `${prefix} ${measured}` : measured;
      callout(anchor, caption, color);
      return value;
    }
    return {at,path:dataPath,curve,band,gap,
      line: (from,to,color,width) => line(at(...from),at(...to),color,width),
      arrow: (from,to,color) => arrow(at(...from),at(...to),color)};
  }
  function axisTicks([lo,hi], count) {
    const approx=(hi-lo)/count, scale=10**Math.floor(Math.log10(approx));
    const step=scale*[1,2,2.5,5,10].reduce((a,b)=>
      Math.abs(Math.log(b*scale/approx)) < Math.abs(Math.log(a*scale/approx)) ? b : a);
    const first=Math.ceil((lo-1e-8*step)/step), last=Math.floor((hi+1e-8*step)/step);
    return Array.from({length:Math.min(20,last-first+1)},(_,i)=>(i+first)*step);
  }
  // The rectangle includes room for axis labels. All returned plot helpers use data units.
  function axes([left,top,width,height], {x,y,xLabel='',yLabel='',xTicks,yTicks}={}) {
    if (width<180 || height<145 || ![left,top,width,height].every(Number.isFinite))
      throw Error('Give axes a rectangle at least 180 wide and 145 high.');
    const w=width-75,h=height-79;
    const horizontal=[left+56,top+32,w,h];
    const f=frame(horizontal,x,y);
    const ticks = (specified,limits,target) => {
      if (specified===undefined) return axisTicks(limits,target);
      if (!Array.isArray(specified) || specified.length>16 ||
          !specified.every(value=>Number.isFinite(value) && value>=limits[0] && value<=limits[1]))
        throw Error('Axis ticks must be finite values inside the axis limits.');
      return [...new Set(specified)].sort((a,b)=>a-b);
    };
    const [xmin,xmax]=x,[ymin,ymax]=y;
    const muted='#4f6472', grid='#dce5ec';
    const number = value => String(+value.toPrecision(4)).replace('-', '−');
    const bottom=f.at(xmin,ymin)[1];
    for (const tick of ticks(xTicks,x,Math.max(2,Math.min(8,Math.floor(w/67))))) {
      const p=f.at(tick,ymin);
      line(p,f.at(tick,ymax),grid,1);
      text(p[0],bottom+15,number(tick),15,muted);
    }
    for (const tick of ticks(yTicks,y,Math.max(2,Math.min(7,Math.floor(h/44))))) {
      const p=f.at(xmin,tick);
      line(p,f.at(xmax,tick),grid,1);
      text(p[0]-8,p[1],number(tick),15,muted,'end');
    }
    f.line([xmin,ymin],[xmax,ymin],muted,1.5);
    f.line([xmin,ymin],[xmin,ymax],muted,1.5);
    if(yLabel)text(horizontal[0],top+15,yLabel,17,ink,'start');
    if(xLabel)text(horizontal[0]+w/2,bottom+35,xLabel,17,ink);
    return f;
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
  // Orthographic geometry with one equal spatial scale and a declared domain.
  function space3d([left, top, width, height], [lo, hi], [azimuth, elevation] = [35, 26]) {
    const position = point => Array.isArray(point) && point.length === 3 && point.every(Number.isFinite);
    if (![left,top,width,height,azimuth,elevation].every(Number.isFinite) ||
        width <= 0 || height <= 0 || Math.abs(elevation) >= 90 || !position(lo) || !position(hi) ||
        lo.some((x,i)=>x>hi[i]) || lo.every((x,i)=>x===hi[i]))
      throw Error('space3d needs a rectangle and ordered three-dimensional bounds.');
    const radians = Math.PI / 180;
    const a = azimuth * radians, e = elevation * radians;
    const ca = Math.cos(a), sa = Math.sin(a), ce = Math.cos(e), se = Math.sin(e);
    const right = [-sa,ca,0], up = [-se*ca,-se*sa,ce], towardsViewer = [ce*ca,ce*sa,se];
    const dot = (p,q) => p[0]*q[0]+p[1]*q[1]+p[2]*q[2];
    const project = p => [dot(p,right), -dot(p,up)];
    const vertices = (a,b) => [a[0],b[0]].flatMap(x =>
      [a[1],b[1]].flatMap(y => [a[2],b[2]].map(z => [x,y,z])));
    const outline = vertices(lo,hi).map(project);
    const xs = outline.map(p=>p[0]), ys = outline.map(p=>p[1]);
    const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    const size = Math.min(x1>x0 ? width/(x1-x0) : Infinity, y1>y0 ? height/(y1-y0) : Infinity);
    if (!Number.isFinite(size)) throw Error('Choose a camera angle that shows the geometry.');
    function at(p) {
      if (!position(p)) throw Error('Use [X,Y,Z] coordinates.');
      const [x,y] = project(p);
      return [left+width/2+size*(x-(x0+x1)/2),top+height/2+size*(y-(y0+y1)/2)];
    }
    function faces(items) {
      const depth = points => points.reduce((sum,p)=>sum+dot(p,towardsViewer),0)/points.length;
      if (!Array.isArray(items) || !items.length || items.length>200 ||
          !items.every(face=>Array.isArray(face.points) && face.points.length>=3 && face.points.every(position)))
        throw Error('Supply 1–200 faces with at least three points each.');
      [...items].sort((a,b)=>depth(a.points)-depth(b.points)).forEach(({points,fill,stroke})=>
        path(points.map(at),stroke||ink,fill||'#f1f5f8',1.5));
    }
    function box(a,b,color = ink, fill = 'none') {
      if (!position(a) || !position(b) || a.some((value,i)=>value>=b[i]))
        throw Error('A 3D box needs distinct lower and upper corners.');
      const points = vertices(a,b);
      if (fill === 'none') {
        for (let i=0;i<8;i++) {
          for (const bit of [1,2,4]) if (!(i&bit)) line(at(points[i]),at(points[i|bit]),color,1.8);
        }
        return;
      }
      const sides = [[[0,2,3,1],[4,5,7,6]],[[0,1,5,4],[2,6,7,3]],[[0,4,6,2],[1,3,7,5]]];
      faces(sides.map((choices,i)=>({points:choices[Number(towardsViewer[i]>=0)].map(j=>points[j]),fill,stroke:color})));
    }
    return {at, faces, box,
      line: (a,b,color,width)=>line(at(a),at(b),color,width),
      arrow: (a,b,color)=>arrow(at(a),at(b),color),
      path: (points,color,fill,weight)=>path(points.map(at),color,fill,weight),
      label: (point,content,color)=>callout(at(point),content,color)};
  }
  // Label snapshots once and compare each value at the same column across rows.
  function stateRows([left, top, width, height], columns, rows) {
    const count = columns.length;
    const literal = value => typeof value === 'string' || Number.isFinite(value);
    if (![left,top,width,height].every(Number.isFinite) || width <= 0 || height <= 0 ||
        count < 1 || count > 12 || rows.length < 2 || rows.length > 10 ||
        !columns.every(c => typeof c === 'string' && c.trim()) || new Set(columns).size !== count ||
        !rows.every(([label, values, focus]) => typeof label === 'string' && label.trim() &&
          Array.isArray(values) && values.length === count && values.every(literal) &&
          (focus === undefined || Number.isInteger(focus) && focus >= 0 && focus < count)))
      throw Error('State rows need unique column names and one value per column. Focus is a zero-based column index.');
    const labelWidth = Math.min(width * .46, Math.max(120, ...rows.map(([label]) => 24 + label.length * 14)));
    const rowHeight = height / (rows.length + 1), cellWidth = (width - labelWidth) / count;
    function fit(content, available) {
      const size = Math.min(21, rowHeight * .52, available / (String(content).length || 1) / .92);
      if (size < 14) throw Error('Shorten the state labels or give the rows more space.');
      return size;
    }
    const center = (col) => left + labelWidth + (col + .5) * cellWidth;
    columns.forEach((label, col) => {
      const y = top + rowHeight / 2, usable = cellWidth - 12;
      const maximum = Math.floor(usable / (14 * .92));
      if (label.length <= maximum) {
        text(center(col), y, label, fit(label, usable), '#4c6072');
        return;
      }
      const words = label.trim().split(/\s+/);
      const breakAt = words.findIndex((_, index) => index > 0 &&
        words.slice(0,index).join(' ').length <= maximum && words.slice(index).join(' ').length <= maximum);
      if (breakAt < 0 || rowHeight < 36)
        throw Error('Shorten the state column headings or give the rows more space.');
      text(center(col), y - 9, words.slice(0,breakAt).join(' '), 14, '#4c6072');
      text(center(col), y + 9, words.slice(breakAt).join(' '), 14, '#4c6072');
    });
    rows.forEach(([label, values, focus], row) => {
      const y = top + (row + 1) * rowHeight;
      text(left + 4, y + rowHeight / 2, label, fit(label, labelWidth - 12), ink, 'start');
      values.forEach((value, col) => {
        const changed = row > 0 && value !== rows[row - 1][1][col];
        const focused = col === focus;
        draw('rect', {x:center(col) - cellWidth / 2 + 4, y:y + 3, width:cellWidth - 8, height:rowHeight - 6,
          rx:5, fill:changed ? '#d9e8fa' : '#f1f5f8', stroke:focused ? '#355f97' : '#dce5eb',
          'stroke-width':focused ? 3 : 1});
        text(center(col), y + rowHeight / 2, value, fit(value, cellWidth - 12),
          changed ? '#284e7a' : ink);
      });
    });
  }
  // Both views use the same vertex order and the same off-diagonal weights.
  function couplings(vertices, matrix, [left,top,side], focus) {
    const n=vertices.length;
    if (n<1 || n>8 || matrix.length!==n || ![left,top,side].every(Number.isFinite) || side/n<=2 ||
        !vertices.every(v=>v.length===3 && Number.isFinite(v[1]) && Number.isFinite(v[2])) ||
        new Set(vertices.map(v=>v[0])).size!==n ||
        !matrix.every(row=>row.length===n && row.every(Number.isFinite)))
      throw Error('Supply labeled positions and one square matrix in matching order.');
    if (focus && !(focus.length===2 && focus.every(i=>Number.isInteger(i) && i>=0 && i<n)))
      throw Error('Choose an existing matrix entry to highlight.');
    const selected=(i,j)=>focus && ((focus[0]===i && focus[1]===j) || (focus[0]===j && focus[1]===i));
    const accent='#9a541e', normal='#556a75', cell=side/n;
    for(let i=0;i<n;i++) {
      for(let j=i+1;j<n;j++) {
        if(matrix[i][j]!==matrix[j][i]) throw Error('Couplings need a symmetric matrix.');
        if(matrix[i][j]!==0)
          line(vertices[i].slice(1),vertices[j].slice(1),selected(i,j)?accent:normal,selected(i,j)?4:2);
      }
    }
    for(let i=0;i<n;i++) {
      const [name,x,y]=vertices[i];
      draw('circle',{cx:x,cy:y,r:16,fill:'#fff',stroke:normal,'stroke-width':2});
      text(x,y,name,15);
      text(left+(i+.5)*cell,top-13,name,15);
      text(left-12,top+(i+.5)*cell,name,15,ink,'end');
      for(let j=0;j<n;j++) {
        const value=matrix[i][j], active=selected(i,j);
        draw('rect',{x:left+j*cell+1,y:top+i*cell+1,width:cell-2,height:cell-2,
          fill:active?'#f7dcbd':value===0?'#f4f6f7':'#e1eaf1'});
        text(left+(j+.5)*cell,top+(i+.5)*cell,String(+value.toPrecision(3)),
             Math.min(17,cell*.39),active?accent:value===0?'#627078':ink);
      }
    }
  }
  function paintView(x, y, width, height, state, paint) {
    if (!state || typeof state.label !== 'string' || !state.label.trim())
      throw Error('Give every view an action or state label.');
    text(x + 4, y + 15, state.label, 21, ink, 'start');
    marks.push(['viewport', {x, y: y + 31, width, height}, '']);
    paint(state, width, height);
    marks.push(['endViewport', {}, '']);
  }
  // Equal local viewports keep comparison geometry independent of the page layout.
  function compare([x, y, width, height], views, paint) {
    const gap = 28;
    if (!Array.isArray(views) || views.length < 2 || views.length > 3 ||
        ![x,y,width,height].every(Number.isFinite) || height < 110 || typeof paint !== 'function')
      throw Error('Give two or three labeled views and a drawing callback.');
    const pane = (width - gap * (views.length - 1)) / views.length;
    if (pane < 160) throw Error('Give each comparison view at least 160 px of width.');
    views.forEach((view, index) => paintView(x + index * (pane + gap), y, pane, height - 36, view, paint));
  }
  // Mark the exact witness and place its label clear of the marker.
  function probe(at, label, offset = [26,-24], color = '#355f97') {
    const point = p => Array.isArray(p) && p.length === 2 && p.every(Number.isFinite);
    if (!point(at) || !point(offset) || typeof label !== 'string' || !label.trim())
      throw Error('A probe needs a point, label and label offset.');
    const [x,y] = at, [dx,dy] = offset, length = Math.hypot(dx,dy);
    if (length < 20 || (Math.abs(dx) < 16 && Math.abs(dy) < 25))
      throw Error('Give the probe label room beside the marker.');
    const along = distance => [x + dx * distance / length, y + dy * distance / length];
    line(along(7),along(length - 11),'#ffffff',5);
    line(along(7),along(length - 11),color,1.8);
    circle(x,y,8,'#ffffff');
    circle(x,y,5.5,color);
    const anchor = Math.abs(dx) < 16 ? 'middle' : dx > 0 ? 'start' : 'end';
    text(x + dx,y + dy,label,18,color,anchor);
  }
  // The SVG renderer measures the label and places it in its own view.
  function callout(at, label, color = ink) {
    if (!Array.isArray(at) || at.length !== 2 || !at.every(Number.isFinite) ||
        typeof label !== 'string' || !label.trim())
      throw Error('A callout needs a point and a readable label.');
    draw('callout',{x:at[0],y:at[1],fill:color},label);
  }
  // Each state uses the same local coordinate system inside its own SVG viewport.
  function snapshots([x, y, width, height], states, paint) {
    if (!Array.isArray(states) || states.length < 2 || states.length > 4 ||
        ![x,y,width,height].every(Number.isFinite) || width <= 0 ||
        height / states.length < 72 || typeof paint !== 'function')
      throw Error('Use two to four snapshots with room for each state.');
    const pitch = height / states.length, body = pitch - 36;
    states.forEach((state, index) => paintView(x,y + index * pitch,width,body,state,paint));
  }
  // Center on the existing header baseline. Reserve one line above the evidence.
  function section(x, y, width, marker, label, color = '#355f97') {
    if (![x,y,width].every(Number.isFinite) || width < 120 || !String(marker).trim() || !String(label).trim())
      throw Error('A section heading needs a position, width, marker and label.');
    draw('rect',{x,y:y-15,width,height:30,fill:'#eef3f7'});
    circle(x+17,y,12,color);
    text(x+17,y,marker,16,'#ffffff');
    text(x+40,y,label,19,ink,'start');
  }
  return {frame,axes,grid,space3d,text,textBox,line,path,arrow,circle,rect,couplings,snapshots,compare,probe,callout,stateRows,section};
})();
