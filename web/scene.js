const NS = 'http://www.w3.org/2000/svg';
export const palette = {teal:'#208878', orange:'#ce763b', ink:'#263c38', muted:'#82908b', blue:'#4385b0', violet:'#9674ad'};
const types = new Set(['circle','rect','arrow','line','text','math','curve','axes','graph']);
const numeric = ['x','y','r','w','h','x2','y2','size','width'];
const color = value => palette[value] || (/^#[0-9a-f]{3,8}$/i.test(value) ? value : 'none');
export function apply(scene,c) {
  if (c.op==='noop') return false;
  if (!/^[\w-]{1,80}$/.test(c.id)) throw Error('Invalid object ID');
  if(c.op==='panel'){
    if(!['projection','curvature','butterfly','threshold','partition','linearization','cohort','links','sampled','schedule','accumulation','linear-map','vector','elimination','codebook','cycle','strips','geometry','array','matrix','plot','tree','layers3d','pointmap','trace','spatial'].includes(c.kind))throw Error('Unknown figure panel.');
    if(JSON.stringify(scene.get(c.id))===JSON.stringify(c))return false;
    if(![...scene.values()].some(v=>v.op==='panel'))scene.clear();
    if(!scene.has(c.id)&&scene.size>=32)throw Error('Figure panel limit reached.');
    scene.set(c.id,c);return true;
  }
  const prior=scene.get(c.id);
  if (c.op==='delete') return scene.delete(c.id);
  if (!prior && c.op!=='create') throw Error('Unknown object '+c.id);
  const obj=c.op==='create'?{type:c.type,id:c.id}:{...prior};
  if (!types.has(obj.type)) throw Error('Unsupported object '+obj.type);
  for(const k of numeric) if(k in c && Number.isFinite(c[k])) obj[k]=Math.max(-10000,Math.min(10000,c[k]));
  for(const k of ['stroke','fill']) if(k in c) obj[k]=String(c[k]).slice(0,20);
  if('text' in c) obj.text=String(c.text).slice(0,2000);
  if('d' in c && /^[MmLlHhVvCcSsQqTtAaZz\dEe.,+\s-]{1,30000}$/.test(c.d)) obj.d=c.d;
  if(Array.isArray(c.points)) obj.points=c.points.slice(0,3000).filter(p=>Array.isArray(p)&&p.length===2&&p.every(Number.isFinite));
  if('dash' in c) obj.dash=!!c.dash;
  if(['start','middle','end'].includes(c.anchor)) obj.anchor=c.anchor;
  if(JSON.stringify(obj)===JSON.stringify(prior)) return false;
  if(!prior && scene.size>=600) throw Error('Scene object limit reached.');
  scene.set(c.id,obj); return true;
}
function node(tag,attrs={}) {
  const n=document.createElementNS(NS,tag);
  for(const [k,v] of Object.entries(attrs)) n.setAttribute(k,v);
  return n;
}
export class Renderer {
  constructor(svg) {
    this.svg=svg; this.group=svg.querySelector('#objects'); this.zoom=1;
  }
  scale(z) {this.zoom=Math.max(.5,Math.min(2,z)); const w=900/this.zoom,h=500/this.zoom; this.svg.setAttribute('viewBox',[(900-w)/2,(500-h)/2,w,h].join(' '));}
  draw(obj,command={}) {
    const id=command.id||obj.id, old=document.getElementById('obj-'+id);
    if(!obj){old?.remove();return;}
    const {type,x=0,y=0,w=100,h=60,x2=100,y2=100}=obj;
    let n;
    switch(type) {
      case 'circle': n=node('circle',{cx:x,cy:y,r:Math.max(0,obj.r??6)});break;
      case 'rect': n=node('rect',{x,y,width:Math.max(0,w),height:Math.max(0,h)});break;
      case 'text': case 'math':
        n=node('text',{x,y,'font-size':obj.size||18,'text-anchor':obj.anchor||'start','font-family':type==='math'?'Georgia,serif':'Arial,sans-serif','font-style':type==='math'?'italic':'normal'});
        n.textContent=obj.text||'';break;
      case 'curve': n=node('path',{d:obj.d||''});break;
      case 'graph': n=node('polyline',{points:(obj.points||[]).map(p=>p.join(',')).join(' ')});break;
      case 'axes': n=node('path',{d:`M${x} ${y-h} l-4 9 m4 -9 l4 9 M${x} ${y-h} V${y} H${x+w} l-9 -4 m9 4 l-9 4`});break;
      case 'arrow': case 'line':
        n=node('line',{x1:x,y1:y,x2,y2});
        if(type==='arrow') n.setAttribute('marker-end','url(#tip)');break;
    }
    const lettering=type==='text'||type==='math';
    n.id='obj-'+id;
    n.setAttribute('fill',color(obj.fill??(lettering?'ink':'none')));
    n.setAttribute('stroke',color(obj.stroke??(lettering?'none':'ink')));
    n.setAttribute('stroke-width',obj.width??2);
    n.setAttribute('stroke-linecap','round');n.setAttribute('stroke-linejoin','round');
    if(obj.dash)n.setAttribute('stroke-dasharray','5 6');
    if(old)old.replaceWith(n);else this.group.append(n);
  }
  restore(scene){this.group.replaceChildren();for(const o of scene.values())this.draw(o);}
}
