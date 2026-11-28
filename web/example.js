// A recorded, deterministic fixture for comparing drawing instructions on the same words.
const objects=[];
function put(type,id,props){objects.push({op:'create',type,id,...props});}
function line(id,x,y,x2,y2,stroke='muted',extra={}){put('line',id,{x,y,x2,y2,stroke,width:1,...extra});}
function label(id,x,y,text,extra={}){put('text',id,{x,y,text,size:15,fill:'muted',...extra});}
for(let i=0;i<=8;i++)line('grid-x'+i,96+i*89,90,96+i*89,376,'#e1e8e3');
for(let i=0;i<5;i++)line('grid-y'+i,96,95+i*69,808,95+i*69,'#e1e8e3');
put('arrow','time-axis',{x:83,y:233,x2:838,y2:233,stroke:'#828f89',width:1.4});
put('arrow','displacement-axis',{x:96,y:378,x2:96,y2:60,stroke:'#828f89',width:1.4});
label('y-name',65,49,'Displacement',{fill:'ink',size:16});
label('x-name',786,266,'Time',{fill:'ink',size:16});
label('origin',77,252,'0');
const group1=objects.length;
put('curve','wave',{d:'M96 233 C145 124 178 95 230 95 C281 95 315 124 364 233 C413 342 446 371 498 371 C549 371 583 342 632 233 C681 124 714 95 766 95 C786 95 802 100 824 111',stroke:'teal',width:4.5});
put('math','formula',{x:566,y:52,text:'x(t) = A sin(ωt)',size:25,fill:'teal'});
const group2=objects.length;
line('amplitude-guide',96,95,230,95,'orange',{dash:true,width:1.6});
put('arrow','amplitude',{x:146,y:228,x2:146,y2:102,stroke:'orange',width:1.8});
label('amp-label',157,171,'A',{fill:'orange',size:20});
for(const [id,x,y] of [['crest',230,95],['trough',498,371],['next-crest',766,95]])put('circle',id,{x,y,r:5.5,fill:'teal',stroke:'#ffffff',width:2});
line('period',230,419,766,419,'teal',{width:1.4});
for(const x of [230,766])line('cap'+x,x,412,x,426,'teal',{width:1.4});
label('period-label',498,450,'Period (T)',{fill:'teal',anchor:'middle',size:17});
export const example={title:'Simple harmonic motion',fixture:true,entries:[
  {at:0,text:'Let’s set up a coordinate system with time on the horizontal axis and displacement on the vertical axis.',commands:objects.slice(0,group1)},
  {at:6200,text:'Draw a sine wave to represent simple harmonic motion. Start at zero and move upward.',commands:objects.slice(group1,group2)},
  {at:13200,text:'Mark the amplitude and show one full period between two consecutive peaks.',commands:objects.slice(group2)}
]};
