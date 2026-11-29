const ink='#203448',muted='#536878',teal='#146c5a',blue='#355f97',red='#a12e36';
const pale=['#dceafb','#d6eee6'], strong=[blue,teal], left=288, step=82, boxWidth=64;
const text=(x,y,s,size=20,c=ink,w=620,anchor='start')=>
  draw('text',{x,y,'font-size':size,'font-weight':w,fill:c,'text-anchor':anchor},s);
const line=(x,y,x2,y2,c='#cfdbdf',w=1.3)=>fig.line([x,y],[x2,y2],c,w);
const rect=(x,y,w,h,fill,stroke='#d7e2e6')=>
  draw('rect',{x,y,width:w,height:h,rx:6,fill,stroke,'stroke-width':1.6});
const center=i=>left+step*i+boxWidth/2;
const keyNames=data.inserts.map(o=>o.key);
const finalState=data.states[data.states.length-1];
function cells(y,owners){
  for(let i=0;i<owners.length;i++){
    const owner=owners[i], on=owner>=0;
    rect(left+step*i,y,boxWidth,46,on?pale[owner]:'#f4f6f7');
    text(center(i),y+31,on?'1':'0',23,on?strong[owner]:muted,700,'middle');
  }
}
function track(i,from,to,c){
  line(center(i),from,center(i),to,c,2);
}
text(22,39,'Two Insertions, One Absent Key',25,ink,735);
text(22,73,'Each hash selects one bit. An insertion turns both selected bits on.',18,muted,550);
text(22,117,'Bit Index',19,muted,680);
for(let i=0;i<data.width;i++)text(center(i),117,String(i),18,muted,650,'middle');

if(data.history){
  text(22,170,'Start Empty',22,ink,700);
  cells(140,Array(data.width).fill(-1));
  for(let row=0;row<data.inserts.length;row++){
    const entry=data.inserts[row],y=224+row*83;
    text(22,y+22,'Insert '+entry.key,22,strong[row],700);
    text(22,y+47,'Set '+entry.bits.join(' and '),17,muted,570);
    cells(y,data.states[row]);
  }
}else{
  text(22,170,'Final Bits',22,ink,700);
  cells(140,finalState);
  for(let row=0;row<data.inserts.length;row++){
    const entry=data.inserts[row],y=224+row*83;
    text(22,y+30,'Insert '+entry.key,22,strong[row],700);
    for(const i of entry.bits){
      track(i,189,y+5,strong[row]);
      rect(left+i*step,y+4,boxWidth,41,pale[row]);
      text(center(i),y+31,'Set',17,strong[row],700,'middle');
    }
  }
}
line(22,379,949,379);
text(22,428,'Query '+data.query.key,23,red,720);
text(22,455,'This key is absent.',17,muted,600);
for(const i of data.query.bits){
  const owner=finalState[i];
  rect(left+i*step,399,boxWidth,54,pale[owner],red);
  text(center(i),433,'Read 1',17,strong[owner],720,'middle');
  text(center(i),482,keyNames[owner],17,strong[owner],700,'middle');
}
rect(22,518,924,69,'#f8edef','#ebcbd0');
text(44,548,'Both queried bits are set. The filter says “possibly present.”',21,red,740);
text(44,574,'One bit came from '+keyNames[0]+' and the other from '+keyNames[1]+'.',18,ink,560);
