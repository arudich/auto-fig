const {samples,sampleRateHz:fs,seconds:t,frequencyHz:f,powerDeciDb:P}=data.dataset;
const x=[0,samples.length/fs],blue=colors.blue.ink,cyan='#a6efff',white='#fff1df';
// Fit the two observed ridges outside the crossing region.
function fit(rising){
  const pts=[];
  t.forEach((s,j)=>{
    if(s>2.2&&s<3.2)return;
    const low=rising===(s<=2.2);
    let k=-1;
    f.forEach((v,i)=>{if((low?v<35:v>35)&&(k<0||P[i][j]>P[k][j]))k=i;});
    const l=P[k-1][j],m=P[k][j],r=P[k+1][j];
    const d=Math.max(-.5,Math.min(.5,.5*(l-r)/(l-2*m+r)));
    pts.push([s,f[k]+d*(f[1]-f[0])]);
  });
  const mx=pts.reduce((s,p)=>s+p[0],0)/pts.length,my=pts.reduce((s,p)=>s+p[1],0)/pts.length;
  const b=pts.reduce((s,p)=>s+(p[0]-mx)*(p[1]-my),0)/pts.reduce((s,p)=>s+(p[0]-mx)**2,0);
  return [my-b*mx,b];
}
const up=fit(true),dn=fit(false),tc=(dn[0]-up[0])/(up[1]-dn[1]),fc=up[0]+up[1]*tc;
const width=929, wave=fig.axes([28,12,width-142,236],{x,y:[-2,2],title:'Waveform',yLabel:'Amplitude',yTicks:[-2,0,2]});
wave.path(samples.map((v,i)=>[i/fs,v]),blue,1);
const p=fig.heatmap([28,255,width,349],{
  columns:t,rows:f,values:P,divisor:10,range:[-55,-5],x,y:[0,80],
  title:'Time–Frequency Power',xLabel:'Time (s)',yLabel:'Frequency (Hz)',legend:'Power Density (dB/Hz)'
});
for(const [view,lo,hi,ink] of [[wave,-2,2,blue],[p,0,80,'white']]){
  const [x1,y1]=view.at(tc,lo),[,y2]=view.at(tc,hi);
  draw('line',{x1,x2:x1,y1,y2,stroke:ink,'stroke-width':1.5,'stroke-dasharray':'5 5'});
}
const point=p.at(tc,fc);
draw('circle',{cx:point[0],cy:point[1],r:8,fill:'none',stroke:'white','stroke-width':2});
for(const [s,y,name,ink,anchor,to,m] of [
  [.55,65,'Falling Sweep',white,'start',.85,dn],[.55,35,'Rising Sweep',cyan,'start',.85,up],
  [4.35,63,'Rising Sweep',cyan,'end',4.2,up],[4.35,36,'Falling Sweep',white,'end',4.2,dn]
]){
  const label=p.at(s,y);
  fig.path([p.at(to,m[0]+m[1]*to),[label[0],label[1]+9]],ink,1.4);
  fig.text(...label,name,16,ink,anchor);
}
fig.text(500,631,`The Sweeps Cross Near ${tc.toFixed(1)} s and ${Math.round(fc)} Hz`,19,blue);
