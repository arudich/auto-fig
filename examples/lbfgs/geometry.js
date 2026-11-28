// All vectors in a diagram share one Cartesian scale. Screen y increases downward.
const ink='#183346', muted='#456274', line='#c7d6dc', faint='#e5ecee';
const newer='#11637a', violet='#705294', green='#086b53', amber='#975321';
const white='#ffffff', zero=[0,0];
function txt(x,y,value,size=19,color=ink,weight=570,anchor='start'){
  draw('text',{x,y,'font-size':size,'font-weight':weight,fill:color,'text-anchor':anchor},value);
}
function rule(x,y,x2,y2,color=line,width=1.4,dash=''){
  const a={x1:x,y1:y,x2,y2,stroke:color,'stroke-width':width};
  if(dash)a['stroke-dasharray']=dash;
  draw('line',a);
}
function box(x,y,w,h,fill){draw('rect',{x,y,width:w,height:h,rx:7,fill});}
function point(x,y,r,col){fig.circle(x,y,r,col);}
function arrow(a,b,col,width=3.2){
  const dx=b[0]-a[0],dy=b[1]-a[1],n=Math.hypot(dx,dy);
  if(n===0)return;
  const h=Math.min(11,n*.35),u=dx/n,v=dy/n;
  const base=[b[0]-h*u,b[1]-h*v];
  rule(...a,...base,col,width);
  const tip=[b,[base[0]-h*.46*v,base[1]+h*.46*u],[base[0]+h*.46*v,base[1]-h*.46*u]];
  draw('polygon',{points:tip.map(p=>p.join(',')).join(' '),fill:col});
}
function coords(x,y,k){return ([a,b])=>[x+k*a,y-k*b];}
function axis(x,y,w,h){
  rule(x-15,y,x+w,y,line);rule(x,y+13,x,y-h,line);
}
function vector(f,a,b,col,width){arrow(f(a),f(b),col,width);}
function band(y,n,title){
  rule(16,y+1,984,y+1,line);
  box(16,y+15,35,32,'#e2eef1');txt(33.5,y+39,n,19,newer,720,'middle');
  txt(67,y+41,title,28,ink,730);
}
function sub(x,y,s){txt(x,y,s,21,ink,700);}
function note(x,y,s,c=muted){txt(x,y,s,17.5,c,550);}
function centered(x,y,s,size=19,c=ink){txt(x,y,s,size,c,650,'middle');}


function add(a,b){return [a[0]+b[0],a[1]+b[1]];}
function scale(a,k){return [a[0]*k,a[1]*k];}
function contours(F) {
  for(const radius of [.52,1.05,1.75,Math.sqrt(7)]){
    const pts=[];
    for(let i=0;i<=180;i++){
      const angle=2*Math.PI*i/180,y=radius*Math.sin(angle)/Math.sqrt(3);
      pts.push(F([radius*Math.cos(angle)-y,y]));
    }
    fig.path(pts,'#bfd0d4','none',1.6);
  }
}
