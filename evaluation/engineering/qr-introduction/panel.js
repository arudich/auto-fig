const ink='#223244', teal='#146c5a', violet='#72548e', muted='#526677';
const text=(x,y,label,size=21,color=ink,weight=550)=>{
  draw('text',{x,y,'font-size':size,'font-weight':weight,fill:color},label);
};
const section=(x,s)=>text(x,55,s,24,ink,720);
const note=(x,y,s)=>text(x,y,s,18,muted,550);
const line=(x,y,x2,y2,stroke='#cad7da',width=1.2)=>{
  fig.line([x,y],[x2,y2],stroke,width);
};
section(20,'A Stores Columns');
section(358,'Q Stores Unit Directions');
section(696,'R Stores Coordinates');
note(20,89,'Draw the two columns as arrows.');
note(358,89,'Start along the first column.');
note(358,114,'Use the perpendicular for the second.');
note(696,89,'Read each column in those');
note(696,114,'same two directions.');

const origin1=[109,330],origin2=[457,330],origin3=[781,330];
function arrow(from, v, scale, color){
  const to=[from[0]+scale*v[0],from[1]-scale*v[1]];
  fig.arrow(from,to,color);
  return to;
}
const dot=(origin)=>fig.circle(origin[0],origin[1],4,ink);
const b=data.a2, a=data.a1, u=data.q1, v=data.q2;
arrow(origin1,a,69,ink);arrow(origin1,b,69,ink);dot(origin1);
text(176,259,'a₁',22,ink,730);text(77,186,'a₂',22,ink,730);
arrow(origin2,u,96,teal);arrow(origin2,v,96,violet);dot(origin2);
text(530,257,'q₁',23,teal,740);text(364,257,'q₂',23,violet,740);
line(463,324,457,318,muted);line(457,318,451,324,muted);
const foot=arrow(origin3,u,69*data.coefficient1,teal);
arrow(foot,v,69*data.coefficient2,violet);
arrow(origin3,b,69,ink);dot(origin3);
text(747,185,'a₂',22,ink,730);
text(826,319,'√2 q₁',20,teal,700);text(848,224,'√2 q₂',20,violet,700);

line(16,365,984,365);
text(20,404,'$A=QR$',36,ink,700);
note(189,400,'Multiply each unit direction by its coordinate and add the arrows.');
note(189,430,'For a₂, the second column of R stores the two marked lengths: √2 along q₁ and √2 along q₂.');
