// All vectors in a diagram share one Cartesian scale. Screen y increases downward.
const ink='#183346', muted='#456274', line='#c7d6dc', faint='#e5ecee';
const older='#8a4925', newer='#11637a', violet='#705294', green='#086b53';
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

// The same two observed moves run through all four sections.
band(0,'1','Measure How a Move Changes the Gradient');
note(18,78,'The Hessian maps a small move to a change in gradient. L-BFGS learns the reverse map from past moves.');
sub(34,120,'Move in Parameter Space');
sub(356,120,'Change in the Gradient');
sub(689,120,'Learn the Inverse Map');
const a=coords(91,258,80),g=coords(402,258,29);
axis(91,258,135,99);axis(402,258,125,123);
vector(a,zero,data.steps[0],older);vector(a,zero,data.steps[1],newer);
txt(109,178,'older  s₁',19,older,700);
txt(145,286,'newer  s₂',19,newer,700);
vector(g,zero,data.slopes[0],older);vector(g,zero,data.slopes[1],newer);
txt(445,158,'y₁  strong slope change',18,older,650);
txt(448,231,'y₂',19,newer,700);
note(356,286,'A rightward move changes both slopes.');
arrow([272,212],[318,212],line);
txt(689,173,'s = change in position',19,muted);
txt(689,202,'y = change in gradient',19,muted);
txt(689,249,'$H_{\\rm new}\\,y=s$',28,green,720);
note(689,280,'Map the newest observed slope');
note(689,302,'change back to its measured move.');

// One inverse-BFGS update, rendered as actions on an arbitrary input vector.
band(329,'2','Use the Newest Pair on an Unfamiliar Gradient');
txt(18,410,'Apply the learned map to the current downhill gradient b = −∇f to get a trial step p.',21,ink,600);
sub(25,457,'Split the Gradient');
sub(364,457,'Correct the Old Estimate');
sub(696,457,'Return the Learned Move');
note(25,486,'Peel off enough y to leave q');
note(25,509,'perpendicular to the measured step s.');
note(364,486,'Map q with the old H. Trim the result');
note(364,509,'along s to make the green arrow');
note(364,532,'perpendicular to y.');
note(696,486,'Add the same number of copies');
note(696,509,'of s that you took out in copies of y.');
const f=coords(83,706,32),f2=coords(535,707,120),f3=coords(816,706,83);

axis(83,706,124,170);
vector(f,zero,data.b,ink);vector(f,zero,data.q,violet);
vector(f,data.b,data.q,newer);
rule(...f([0,.23]),...f([.23,.23]),muted,1);
rule(...f([.23,.23]),...f([.23,0]),muted,1);
txt(153,551,'b',21,ink,720);txt(55,622,'q',21,violet,720);
txt(65,577,'−αy',20,newer,720);
txt(121,733,'parallel to s',16,muted);
const r=data.r,t=data.t,p=data.p;
rule(...f2([-1.17,1.17]),...f2([.16,-.16]),line,2,'5 4');
vector(f2,zero,r,violet);vector(f2,zero,t,green);vector(f2,r,t,green);
vector(f2,zero,[.48,.48],newer,2.2);
const corner=.075;
rule(...f2([-corner,corner]),...f2([0,2*corner]),muted,1.6);
rule(...f2([0,2*corner]),...f2([corner,corner]),muted,1.6);
txt(604,661,'y',18,newer,700);
point(...f2(zero),3,ink);txt(500,609,'$r=H_{\\rm old} q$',19,violet,650);
txt(419,585,'−βs',19,green,700);
txt(413,666,'t',21,green,720);

vector(f3,zero,t,green);vector(f3,t,p,newer);vector(f3,zero,p,ink);
point(...f3(zero),3,ink);txt(741,656,'t',21,green,720);
centered(829,618,'αs',20,newer);txt(918,650,'p',21,ink,720);
txt(25,779,'$q=b-\\alpha y$',23,violet,650);
txt(365,779,'$t=r-\\beta s$',23,green,650);
txt(696,779,'$p=t+\\alpha s$',23,ink,650);
note(25,815,'$\\alpha=(s^Tb)/(s^Ty)$');note(365,815,'$\\beta=(y^Tr)/(y^Ts)$');
note(696,815,'If b = y, then q = 0 and p = s.');
box(16,845,968,107,'#f1f6f7');
txt(35,876,'The Inverse-BFGS Update',19,ink,700);
note(660,875,'ρ = 1/(sᵀy), with sᵀy > 0');
txt(37,915,'$H_{new}=$',27);
txt(150,915,'$(I-\\rho s y^T)$',27,green);
txt(365,915,'$H_{old}$',27,violet);
txt(497,915,'$(I-\\rho y s^T)$',27,newer);
txt(729,915,'$+\\;\\rho ss^T$',27,ink);
note(150,939,'trim along s');note(365,939,'old map');note(497,939,'peel off y');note(757,939,'restore αs');

txt(32,987,'Why Trim the Old Step?',21,green,710);
note(32,1016,'The inverse Hessian is symmetric. If it sends y to s, then any input perpendicular to s');
note(32,1042,'must land perpendicular to y. The green arrow is the old estimate corrected to meet that condition.');

// Each pair stores a coefficient on the way in and consumes its own coefficient on the way out.
band(1076,'3','Nest the Same Operation to Get Two Loops');
note(18,1152,'The old map may contain another pair. Strip each pair in turn, scale what remains, then rebuild in reverse.');
sub(30,1204,'Downhill Gradient');
centered(379,1204,'Newest Pair',21,newer);centered(633,1204,'Older Pair',21,older);
txt(831,1204,'Base Map',21,ink,700);
rule(380,1251,380,1324,newer,1.6,'4 4');rule(634,1251,634,1324,older,1.6,'4 4');
txt(43,1252,'b',25,ink,720);arrow([83,1243],[233,1243],muted,2.2);
centered(377,1250,'Peel off  α₂ y₂',20,newer);arrow([467,1242],[527,1242],muted,2.2);
centered(631,1250,'Peel off  α₁ y₁',20,older);arrow([723,1242],[796,1242],muted,2.2);
box(314,1270,133,31,'#e3eff2');centered(380,1292,'save α₂ = 2',16,newer);
box(568,1270,133,31,'#f6ece4');centered(634,1292,'save α₁ = ¾',16,older);
txt(150,1230,'new → old',15,muted,600,'middle');
box(805,1221,150,111,'#eef2f4');centered(880,1262,'H₀ q = γq',21);
centered(880,1300,'here γ = ½',17,muted);
rule(805,1310,785,1310,muted,2);rule(785,1310,785,1344,muted,2);arrow([785,1344],[727,1344],muted,2.2);
centered(632,1350,'Trim, return  α₁ s₁',18,older);arrow([533,1344],[479,1344],muted,2.2);
centered(377,1350,'Trim, return  α₂ s₂',18,newer);arrow([270,1344],[87,1344],muted,2.2);
txt(43,1351,'p',25,ink,720);txt(150,1330,'old → new',15,muted,600,'middle');
note(20,1391,'Recompute β on each return. With m stored pairs and n parameters, each direction costs O(mn) work and memory.');

// Curves and arrows are computed from the same quadratic, initial scale and iterate.
// f = .5 ((u+v)^2 + 3v^2). Each ellipse is sampled in whitened coordinates.
band(1420,'4','See the Step Change as Each Pair Is Added');
note(18,1498,'Same point, same gradient. The base step overshoots. Two measured pairs turn the step toward the minimum.');
const stages=['Base Scale Alone','After the Older Pair','After Both Pairs'],colors=[violet,older,newer];
for(let j=0;j<3;j++){
 const cx=161+335*j,F=coords(cx,1635,39),s=data.start,v=data.directions[j];
 centered(cx,1541,stages[j],21,colors[j]);
 for(const radius of [.58,1.15,1.9,Math.sqrt(7)]){
   const pts=[];
   for(let k=0;k<=220;k++){
     const theta=2*Math.PI*k/220,y=radius*Math.sin(theta)/Math.sqrt(3);
     pts.push(F([radius*Math.cos(theta)-y,y]));
   }
   fig.path(pts,'#b1c4c9','none',1.6);
 }
 const end=[s[0]+v[0],s[1]+v[1]];
 vector(F,s,end,colors[j],3.5);point(...F(s),4.4,ink);point(...F(zero),3.8,green);
 centered(cx,1738,'Trial loss   '+data.endLoss[j].toFixed(2),20,colors[j]);
}
txt(23,1780,'●',18,ink);note(44,1780,'current point · loss 3.50');
txt(278,1780,'●',18,green);note(300,1780,'minimum');
note(458,1780,'Equal-loss curves of  f(u, v) = ½(u² + 2uv + 4v²).');
