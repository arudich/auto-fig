// Use the source segment and radius at a common scale for both obstacles.
const blue='#355f97',teal='#146c5a',ink='#233749',red='#a12e36',muted='#516575';
const x1=150,x2=x1+.8*data.length, y=171, r=.8*data.radius;
const label=(x,y,value,size=19,fill=ink,weight=600)=>{
  draw('text',{x,y,'font-size':size,'font-weight':weight,fill},value);
};
const d='M'+x1+' '+(y-r)+' H'+x2+' a'+r+' '+r+' 0 0 1 0 '+2*r+
  ' H'+x1+' a'+r+' '+r+' 0 0 1 0 '+(-2*r)+' Z';
draw('path',{d,fill:'#e1f0ec',stroke:teal,'stroke-width':2});
fig.line([x1,y],[x2,y],blue,4);
label(55,294,'Blue segment: route of the disk center',18,muted,600);
label(55,321,'Shaded capsule: every point the disk can touch',18,teal,690);
const [hit,clear]=data.queries;
function marker(q,side,color,ty){
  const x=x1+.8*q.along, yy=y+side*.8*q.distance;
  draw('line',{x1:x,y1:y,x2:x,y2:yy,stroke:color,'stroke-width':2,'stroke-dasharray':'5 5'});
  fig.circle(x,y,3.8,blue);fig.circle(x,yy,6.3,color);
  label(x+12,yy+ty,q.name,20,color,720);
  label(x+12,ty<0?y-38:y+43,q.radii+'r',18,color,650);
}
marker(hit,1,red,21);
marker(clear,-1,ink,-10);
label(650,86,'Compare to the Disk Radius',25,ink,720);
label(650,131,'P  ·  0.7r From the Route',20,red,710);
label(650,159,'Inside the swept region',19,ink,590);
label(650,193,'The disk hits P.',19,red,710);
label(650,240,'Q  ·  1.3r From the Route',20,ink,710);
label(650,268,'Outside the swept region',19,ink,590);
label(650,302,'The disk clears Q.',19,teal,710);
