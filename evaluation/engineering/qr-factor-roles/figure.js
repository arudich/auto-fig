const ink='#203448', teal='#146c5a', purple='#72548e', muted='#516575';
const blue='#355f97', amber='#9a551c', lineColor='#d2dde2';
function text(x,y,label,size=19,color=ink,weight=550,anchor='start'){
  draw('text',{x,y,'font-size':size,'font-weight':weight,fill:color,'text-anchor':anchor},label);
}
function line(a,b,color=lineColor,w=1.3){fig.line(a,b,color,w);}
function heading(x,y,label){text(x,y,label,24,ink,720);}

heading(20,42,'Track Both Columns on One Grid');
text(20,70,'The dotted axes follow the two new directions.',17,muted);
const origin=[235,407], scale=142;
const point=([x,y])=>[origin[0]+scale*x,origin[1]-scale*y];
const arrow=(u,v,color)=>fig.arrow(point(u),point(v),color);
const [a1,a2]=data.columns, [q1,q2]=data.directions, foot=data.secondParallel;
for(let x=-1;x<=1;x++) line(point([x,0]),point([x,2.15]));
for(let y=0;y<=2;y++) line(point([-1.2,y]),point([1.55,y]));
for(const v of [q1,q2]){
  const end=point(v.map(t=>t*1.77));
  draw('line',{x1:origin[0],y1:origin[1],x2:end[0],y2:end[1],stroke:'#a7b6bf','stroke-width':1.2,'stroke-dasharray':'5 5'});
}
arrow([0,0],a1,blue);arrow([0,0],a2,amber);
arrow([0,0],q1,teal);arrow([0,0],q2,purple);
arrow(foot,a2,purple);
fig.circle(...origin,3.7,ink);
line(point([.07,.07]),point([0,.14]),muted);line(point([0,.14]),point([-.07,.07]),muted);
text(397,268,'a₁',23,blue,730);
text(189,130,'a₂',23,amber,730);
text(281,317,'q₁',22,teal,730);
text(92,320,'q₂',22,purple,730);
text(335,193,'√2 q₂',22,purple,720);
text(23,456,'a₁ is along q₁. Reaching a₂ also takes a move along q₂.',17,muted,600);

line([507,21],[507,465]);
heading(541,42,'Read the Three Matrices');
function matrix(x,y,name,factor,arr,heads,headColors,cellColor,shadow){
  text(x,y+14,name,28,ink,740);
  if(factor)text(x+49,y+14,factor,21,ink,620);
  const bx=x+129;
  if(shadow)draw('rect',{x:bx+49,y:y-16,width:38,height:65,rx:4,fill:'#fcf1df'});
  line([bx+8,y-17],[bx,y-17],ink,2);
  line([bx,y-17],[bx,y+49],ink,2);
  line([bx,y+49],[bx+8,y+49],ink,2);
  line([bx+88,y-17],[bx+96,y-17],ink,2);
  line([bx+96,y-17],[bx+96,y+49],ink,2);
  line([bx+96,y+49],[bx+88,y+49],ink,2);
  heads.forEach((h,i)=>text(bx+26+i*44,y-27,h,17,headColors[i],730,'middle'));
  arr.forEach((row,j)=>row.forEach((v,i)=>text(bx+26+i*44,y+9+j*29,String(v).replace('-','−'),22,cellColor(j,i),660,'middle')));
}
const orig=['a₁','a₂'],origColors=[blue,amber], basis=['q₁','q₂'],basisColors=[teal,purple];
matrix(543,103,'A =','',data.A,orig,origColors,(_j,i)=>origColors[i],true);
text(797,100,'Original',20,ink,700);text(797,125,'columns',20,ink,700);
matrix(543,222,'Q =','1/√2',data.Q,basis,basisColors,(_j,i)=>basisColors[i]);
text(797,204,'Perpendicular',20,ink,700);text(797,229,'unit directions',20,ink,700);
matrix(543,349,'R =','√2',data.R,orig,origColors,(j)=>basisColors[j],true);
text(797,342,'Amount along q₁',18,teal,700);text(797,379,'Amount along q₂',18,purple,700);
text(544,456,'Column aⱼ uses the weights in column j of R.',17,muted,600);

line([20,486],[984,486]);
heading(20,531,'Rebuild Each Column by Adding Its Components');
text(28,579,'a₁  =',24,blue,720);text(103,579,'√2 q₁',24,teal,720);text(177,579,'+  0 q₂',24,purple,720);
text(29,612,'The first column needs no q₂ component.',16,muted);
text(381,579,'a₂  =',24,amber,720);text(458,579,'√2 q₁',24,teal,720);text(534,579,'+  √2 q₂',24,purple,720);
text(381,612,'Their sum reaches the tip of a₂.',16,muted);
draw('rect',{x:765,y:544,width:211,height:67,rx:8,fill:'#eef4f4'});
text(871,584,'A = QR',29,ink,740,'middle');
