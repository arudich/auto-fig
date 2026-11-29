const ink='#203448',teal='#146c5a',violet='#72548e',muted='#516575';
const txt=(x,y,word,size=21,color=ink,weight=600)=>
  draw('text',{x,y,'font-size':size,'font-weight':weight,fill:color},word);
const line=(x,y,u,v,color='#cedadd',width=1.4)=>fig.line([x,y],[u,v],color,width);

txt(26,48,'Build the Second Column in Q’s Directions',24,ink,720);
txt(26,79,'Original columns and Q directions on one grid.',17,muted);
const origin=[230,361],k=128;
const point=([x,y])=>[origin[0]+k*x,origin[1]-k*y];
const drawArrow=(v,color)=>fig.arrow(origin,point(v),color);
const [a1,a2]=data.columns;
const [q1,q2]=data.basis;
for(let i=-1;i<=2;i++){
  line(origin[0]+i*k,104,origin[0]+i*k,origin[1]+18);
}
for(let i=0;i<=2;i++)line(53,origin[1]-i*k,488,origin[1]-i*k);
line(origin[0],104,origin[0],origin[1]+19,'#9eb1b8',1.4);
line(53,origin[1],488,origin[1],'#9eb1b8',1.4);

drawArrow(a1,ink);drawArrow(a2,ink);drawArrow(q1,teal);drawArrow(q2,violet);
const foot=data.along;
fig.line(point([.08,.08]),point([0,.16]),muted,1.2);
fig.line(point([0,.16]),point([-.08,.08]),muted,1.2);
fig.arrow(point(foot),point(a2),violet);
fig.circle(...origin,4,ink);
txt(371,243,'a₁ = √2 q₁',19);
txt(190,101,'a₂',22,ink,730);
txt(273,289,'q₁',22,teal,730);
txt(104,268,'q₂',22,violet,730);
txt(321,173,'Add √2 q₂',20,violet,700);

line(517,30,517,440);
txt(545,48,'Read the Same Example as Matrices',24,ink,720);
txt(545,79,'A holds the original columns. Q holds the unit directions.',17,muted);
txt(545,104,'R tells you how far to go along each of those directions.',17,muted);

function matrix(x,y,name,scale,entries,colors){
  txt(x,y,name,31,ink,730);
  if(scale)txt(x+54,y,scale,23,ink,640);
  const left=x+132;
  line(left,y-24,left,y+39,ink,2);
  line(left,y-24,left+8,y-24,ink,2);
  line(left,y+39,left+8,y+39,ink,2);
  line(left+92,y-24,left+92,y+39,ink,2);
  line(left+84,y-24,left+92,y-24,ink,2);
  line(left+84,y+39,left+92,y+39,ink,2);
  for(let row=0;row<2;row++)for(let col=0;col<2;col++){
    txt(left+20+38*col,y+28*row,String(entries[row][col]),23,colors[row][col],680);
  }
}
matrix(555,151,'A =','',data.A,[[ink,ink],[ink,ink]]);
matrix(555,246,'Q =','1/√2',data.Q,[[teal,violet],[teal,violet]]);
matrix(555,341,'R =','√2',data.R,[[teal,teal],[violet,violet]]);
txt(804,341,'Along q₁',17,teal,680);txt(804,369,'Along q₂',17,violet,680);
txt(546,424,'$A=QR$',28,ink,720);
txt(673,423,'Each column of R rebuilds one column of A.',16,muted,550);
