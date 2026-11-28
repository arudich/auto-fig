// Project positions and their actual quadratic loss into one oblique view.
// A level curve satisfies (u+v)^2 + 3v^2 = radius^2.
function height([u,v]) {
  const a=data.hessian;
  return .5*(u*(a[0][0]*u+a[0][1]*v)+v*(a[1][0]*u+a[1][1]*v));
}
function view([u,v],z){return [235+48*u+23*v,222+7*u-13*v-22*z];}
function onBowl(pos){return view(pos,height(pos));}
function ringPoint(radius,angle){
  const v=radius*Math.sin(angle)/Math.sqrt(3);
  return [radius*Math.cos(angle)-v,v];
}
const outer=3.2;
function ring(radius){
  return Array.from({length:121},(_,i)=>onBowl(ringPoint(radius,2*Math.PI*i/120)));
}
// Shade the sloping surface itself. Screen depth determines paint order.
const tiles=[];
for(let j=0;j<16;j++){
  for(let i=0;i<60;i++){
    const a=2*Math.PI*i/60, b=2*Math.PI*(i+1)/60;
    const r0=outer*j/16,r1=outer*(j+1)/16;
    const [u,v]=ringPoint((r0+r1)/2,(a+b)/2);
    const [du,dv]=data.hessian.map(row=>row[0]*u+row[1]*v);
    const light=(.55*du-.35*dv+1)/Math.hypot(du,dv,1);
    const mix=Math.max(0,Math.min(1,.5+.40*light));
    const rgb=[156+84*mix,187+60*mix,193+55*mix].map(Math.round);
    tiles.push({depth:7*u-13*v+7*height([u,v]),color:'rgb('+rgb.join(',')+')',
      points:[ringPoint(r0,a),ringPoint(r1,a),ringPoint(r1,b),ringPoint(r0,b)].map(onBowl)});
  }
}
for(const tile of tiles.sort((a,b)=>a.depth-b.depth)){
  draw('polygon',{points:tile.points.map(p=>p.join(',')).join(' '),fill:tile.color,stroke:tile.color,'stroke-width':.45});
}
fig.path(ring(outer),'#7f9fa7','none',1.6);
for(let j=1;j<=8;j++){
  const radius=outer*(1-j/9);
  fig.path(ring(radius),'#9eb6bb','none',1.0);
}
for(let i=0;i<20;i++){
  const angle=2*Math.PI*i/20;
  const points=Array.from({length:51},(_,j)=>onBowl(ringPoint(outer*j/50,angle)));
  fig.path(points,'#acc1c4','none',.9);
}
function trace(step,color){
  const points=Array.from({length:61},(_,i)=>onBowl(add(data.start,scale(step,i/60))));
  fig.path(points,white,'none',6.5);fig.path(points,color,'none',3.6);
  arrow(points[51],points[60],color,3.8);
  return points[60];
}
const overshoot=trace(data.directions[0],violet), learned=trace(data.p,newer);
const origin=onBowl(data.start), minimum=onBowl(zero);
point(...origin,5,ink);point(...minimum,3.8,green);
rule(overshoot[0],overshoot[1]-4,301,66,violet,1.4);
txt(282,52,'scaled downhill step',17,violet,700);
rule(origin[0]-4,origin[1],102,157,ink,1.4);
txt(20,165,'start',17,ink,700);
rule(learned[0]+4,learned[1],325,207,newer,1.4);
txt(331,211,'learned step',17,newer,700);
txt(197,251,'valley floor',17,green,680);
arrow([46,122],[46,60],muted,2.4);txt(20,46,'loss height',16,muted,650);

sub(501,40,'Which Step Heads for the Valley Floor?');
function definition(y,symbol,meaning,color){
  txt(504,y,symbol,23,color,730);txt(636,y,meaning,19,ink,550);
}
definition(88,'x','position in the parameter plane',newer);
definition(126,'f(x)','loss at that position (height)',green);
definition(164,'$\\nabla\\, f(x)$','slope along each parameter',violet);
rule(503,186,978,186,line);
note(503,216,'The Hessian of the loss describes how those slopes');
note(503,240,'change as you move across the surface.');
