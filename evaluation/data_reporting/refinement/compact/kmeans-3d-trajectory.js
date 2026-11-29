const {points,states}=data.dataset, last=states.length-1;
const palette=[colors.blue.ink,colors.teal.ink,colors.orange.ink];
const lo=[-5,-4,-4],hi=[5,6,5];
fig.textBox([32,6,926,34],'Same Points and Camera · Dot Color Shows Assignment · Diamonds Mark Centers',{size:18});
const stages=[0,2,last].map((i,k)=>({i,label:['Initialization','Middle Iteration','Convergence'][k]+' · '+i}));
fig.compare([34,58,930,300],stages,(view,w,h)=>{
  const p=fig.space3d([12,6,w-24,214],[lo,hi]), s=states[view.i];
  const floor=(a,b)=>[a,b,lo[2]];
  for(let x=lo[0];x<=hi[0];x+=2)p.line(floor(x,lo[1]),floor(x,hi[1]),'#dbe4ed',.8);
  for(let y=lo[1];y<=hi[1];y+=2)p.line(floor(lo[0],y),floor(hi[0],y),'#dbe4ed',.8);
  p.scatter(points,{groups:s.labels,palette});
  s.centers.forEach((q,i)=>{
    if(view.i)p.path(states.slice(0,view.i+1).map(step=>step.centers[i]),palette[i], 'none',2);
    const [x,y]=p.at(q);
    fig.path([[x,y-7],[x+7,y],[x,y+7],[x-7,y]],'#ffffff',palette[i],1.4);
  });
  const note=view.i===0?'Three Seeds in One Cloud':s.changed+' Assignment Changes';
  fig.textBox([12,225,w-24,32],note,{size:17,align:'center'});
});
fig.strip([290,363,420,29],['Center 0','Center 1','Center 2'],{palette:{'Center 0':colors.blue,'Center 1':colors.teal,'Center 2':colors.orange},size:16});
const values=states.map((s,i)=>[i,s.inertia]);
const p=fig.axes([34,405,930,210],{
  x:[-.25,last+.25],y:[0,1750],xLabel:'Center Updates',title:'Within-Cluster Sum of Squared Distances',
  xTicks:values.map(([i])=>i),yTicks:[0,500,1000,1500]
});
p.path(values,colors.blue.ink,3);
values.forEach(([i,v])=>{
  const a=p.at(i,v);
  fig.circle(...a,4,colors.blue.ink);
  if(i===last||i===0)fig.text(a[0],a[1]-15,String(Math.round(v)),16,colors.blue.ink);
});
