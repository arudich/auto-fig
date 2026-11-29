const {waitingMinutes:x,eruptionMinutes:y,density:z,densityScale:s}=data.dataset;
const p=fig.heatmap([33,18,919,506],{
  columns:x,rows:y,values:z,divisor:s,range:[0,.04],
  xLabel:'Waiting Time (min)',yLabel:'Eruption Duration (min)',legend:'Density (per min²)'
});
const peaks=[{v:-1},{v:-1}];
z.forEach((row,j)=>row.forEach((v,i)=>{
  const k=+(y[j]>=3.3);
  if(v>peaks[k].v)peaks[k]={v,x:x[i],y:y[j]};
}));
peaks.forEach(({x,y},i)=>{
  const at=p.at(x,y), name=i?'Long Eruptions':'Short Eruptions';
  draw('circle',{cx:at[0],cy:at[1],r:6,fill:'none',stroke:'white','stroke-width':2});
  fig.callout(at,`${name} · ${Math.round(x)} Min Wait · ${y.toFixed(1)} Min Eruption`,colors.blue.ink);
});
