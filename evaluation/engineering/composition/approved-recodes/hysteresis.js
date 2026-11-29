const T=[47,49,51,49,52,49,51,47,49],lo=48,mid=50,hi=52,focus=[1,5];
const {blue,teal,purple}=colors;
let on=false;
const word=b=>b?'ON':'OFF';
const hysteresis=T.map(t=>word(on=t>=hi||(t>lo&&on)));
const single=T.map(t=>word(t>=mid));
const box=(region,label,size,color,align='left')=>fig.textBox(region,label,{size,color,align,weight:700});
box([36,5,190,33],'Temperature (°C)',21);
box([236,5,590,33],'Illustrative Readings · Both Fans Start OFF',17);
const p=fig.sampleTrace([236,48,728,200],T,{
  range:[46,53],guides:[[hi,'52 °C · Switch ON',teal],[mid,'50 °C · Single Cutoff',blue],[lo,'48 °C · Switch OFF',teal]],
  band:[lo,hi,teal],focus,focusDepth:359
});
box([36,200,175,24],'Reading (°C)',16);
box([36,226,175,24],'Time Step →',16);
fig.line([36,258],[964,258],'#cbd7d5');
for (const [i,[name,states,tone,rule]] of [
  ['Single Threshold',single,blue,'ON at 50 °C or Above\nOFF Below 50 °C'],
  ['With Hysteresis',hysteresis,teal,'ON at 52 °C or Above\nOFF at 48 °C or Below\nBetween: Keep Last State']
].entries()) {
  const y=276+77*i;
  box([36,y-6,194,28],name,21,tone.ink);
  box([36,y+24,191,i?58:39],rule,15);
  const {changes}=fig.strip([p.left,y,p.width,34],states,{tone,palette:{ON:tone,OFF:colors.neutral},previous:'OFF'});
  box([p.left+p.width+7,y,158,34],changes+' Switches',20,tone.ink);
}
focus.forEach((i,j)=>{
  fig.line([p.x(i),391],[p.x(i),416],purple.ink,1.6);
  fig.strip([236+245*j,416,242,38],[[`Step ${i+1} · ${T[i]} °C: ${hysteresis[i-1]} → ${hysteresis[i]}`,purple]],{size:17});
});
box([36,464,928,36],'Same Temperature, Different Fan States: The Previous State Decides',19,purple.ink,'center');
