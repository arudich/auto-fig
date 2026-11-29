const {events,estimates:e,initialUnits}=data.dataset;
const [end,s,lo,hi]=e[e.length-1], b=colors.blue, t=colors.teal, o=colors.orange;
const p=fig.axes([32,10,699,338],{x:[0,end],y:[0,1],title:'Kaplan–Meier Survival',
 xLabel:'Test Time (Hours)',yLabel:'Survival Probability',xLabelGap:32});
p.stepBand(e.map(([x,,lo,hi])=>[x,lo,hi]),b.fill);
p.step(e.map(([x,s])=>[x,s]),b.ink);
const [x,y]=p.at(end,s), [first,bottom]=p.at(0,0), rail=412;
fig.guide([x,y],[x,rail],t.ink);
fig.circle(x,y,4,b.ink);
const pct=v=>`${+(100*v).toFixed(1)}%`;
fig.rect({x:760,y:85,width:208,height:180,rx:9,fill:b.fill});
fig.textBox([775,100,178,30],`At ${end} Hours`,{size:17,color:b.ink});
fig.textBox([775,135,178,56],pct(s),{size:38,weight:700,color:b.ink});
fig.textBox([775,188,178,71],`Estimated Survival\n95% Interval\n${pct(lo)}–${pct(hi)}`,{size:16,color:b.ink});
fig.textBox([760,276,208,67],'Band shows a 95% interval for survival at each time.',{size:15});
fig.text(first,373,`Test Timeline · ${initialUnits} Items`,20,undefined,'start');
fig.line([first,rail],[x,rail],'#8194a0',1.6);
const diamond=(x,y,c)=>fig.path([[x,y-6],[x+6,y],[x,y+6],[x-6,y]],c,'#ffffff',2);
for(const [hour,n,c] of events){
  const [i]=p.at(hour,0);
  if(n)fig.line([i,rail-8],[i,rail+8],o.ink,2);
  if(c){diamond(i,rail,t.ink);fig.text(i+14,rail,`×${c} at ${hour} h`,16,t.ink,'start');}
}
fig.line([first,450],[first,466],o.ink,2);
fig.textBox([first+14,436,300,52],'Notch · One Failure\nEstimated survival drops.',{size:16,color:o.ink});
diamond(480,458,t.ink);
fig.textBox([495,436,400,52],'Diamond · Removed While Operating\nObservation ends and the estimate holds.',{size:16,color:t.ink});
fig.textBox([first,505,866,42],'Intervals use Greenwood’s standard error on the log survival scale.',{size:15});
