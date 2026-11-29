const d=data.dataset,b=colors.blue.ink,o=colors.orange.ink,t=colors.teal.ink,
 nz=colors.neutral.ink;
const step=(p,values,c,width,lo=0,hi=1)=>
  p.step(d.x.map((x,i)=>[x,values[i]]).filter(([x])=>x>=lo&&x<=hi),c,{where:'mid',width});
const top=fig.axes([26,10,w-52,203],{x:[0,1],y:[-.15,1.2],yTicks:[0,1],
 title:'Translate the Square Pulse',xLabel:'Normalized Position',yLabel:'Pulse Value'});
step(top,d.initial,t,2.5); step(top,d.exact,nz,2);
for(const [x,label,c] of [[.245,'Initial Pulse',t],[.495,'Exact Shift',nz]])
  fig.text(...top.at(x,.65),label,15,c);
top.arrow([.245,.32],[.495,.32],t);
fig.rect({x:84,y:233,width:w-168,height:35,rx:4,fill:'#edf1f4'});
fig.text(w/2,250,`${d.steps} time steps · ${d.courant} cell widths per step`,17);
for(const [i,values,title,c,caption] of [
 [0,d.upwind,'Upwind · Blurred Edges',b,'The sharp edges spread into ramps.'],
 [1,d.laxWendroff,'Lax–Wendroff · Ringing',o,'Ripples dip below 0 and peak above 1.']]){
  const left=26+i*481;
  const p=fig.axes([left,278,467,245],{x:[.24,.76],y:[-.28,1.35],title,
   yLabel:'Pulse Value',xLabel:'Normalized Position'});
  const count=d.x.length, start=d.exact.indexOf(1)/count, end=(d.exact.lastIndexOf(1)+1)/count;
  for(const [a,b] of [[[start,0],[start,1]],[[start,1],[end,1]],[[end,1],[end,0]]])
    p.guide(a,b,nz);
  step(p,values,c,2.5,.24,.76);
  if(i)for(const extreme of [Math.min(...values),Math.max(...values)]){
    const q=p.at(d.x[values.indexOf(extreme)],extreme);
    fig.probe(q,extreme.toFixed(2),extreme<0?[-28,-29]:[31,-25],c);
  }
  fig.textBox([left+56,530,375,38],caption,{size:17,color:c});
}
fig.guide([80,592],[128,592],nz);
fig.text(140,592,'Exact Final Pulse',15,nz,'start');
