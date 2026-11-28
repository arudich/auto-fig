// Group symbols by the quantities their arrows measure.
box(15,8,462,197,'#f3f1f7');box(500,8,484,197,'#edf4f3');
txt(32,43,'Gradient Space',22,violet,730);note(32,73,'Slope per parameter');
txt(522,43,'Parameter Space',22,newer,730);note(522,73,'Displacements in the parameter plane');
function entry(x,y,symbol,meaning,c){
  txt(x,y,symbol,20,c,730);txt(x+29,y,meaning,18,ink,550);
}
entry(34,111,'y','change in slope during the last move',newer);
entry(34,147,'b','downhill gradient at today’s position',ink);
entry(34,183,'q','part of b left for the older estimate',violet);
entry(523,108,'s','last measured move',newer);
entry(523,135,'r','step proposed for q',violet);
entry(523,162,'t','step for q after correction',green);
entry(523,189,'p','combined trial step',ink);

band(229,'1','Store What One Move Taught Us');
note(18,309,'Measure the slopes of the same loss before and after a move. Their difference reveals curvature along that move.');
sub(28,362,'Position Change  s');sub(354,362,'Gradient Change  y');sub(689,362,'What the Pair Teaches');
const move=coords(68,454,136); vector(move,zero,data.steps[1],newer,4);
point(...move(zero),5,ink);point(...move(data.steps[1]),4,newer);
txt(43,487,'before',17,ink,650);txt(182,487,'after',17,newer,650);
txt(124,440,'s',22,newer,720);
note(28,549,'Subtract the two positions.');note(28,573,'Here s points one unit right.');
const grad=coords(530,391,21),before=data.gradients[1],after=data.gradients[2];
vector(grad,zero,before,'#8a9ca5',3.1);vector(grad,zero,after,ink,3.1);
vector(grad,before,after,newer,4);
txt(399,529,'before',16,muted,650);txt(504,479,'after',16,ink,650);txt(448,504,'y',20,newer,720);
note(354,549,'y = slope after − slope before');note(354,573,'Both slopes belong to the same loss f.');
box(675,378,309,144,'#eaf3f4');
centered(830,415,'Inverse-Hessian Estimate',20,newer);
centered(830,460,'$H_{\\rm new}\\,y=s$',30,newer);
centered(830,497,'gradient change → position change',16,newer);
note(675,549,'The loss Hessian takes s to y here.');note(675,573,'Our inverse estimate H takes y to s.');

band(608,'2','Split Today’s Gradient Into a Known Part and a Remainder');
txt(20,688,'$b=-\\nabla\\, f(x)$',24,ink,700);
note(202,687,'Today’s downhill gradient. Use the stored change y from the previous move to split it.');
const F=coords(80,901,37),y=data.slopes[1],twice=scale(y,data.alpha[0]);
axis(80,901,186,195);
vector(F,zero,data.b,ink,3.4);vector(F,zero,y,newer,4);vector(F,y,twice,newer,4);
vector(F,twice,data.b,violet,4);
txt(154,713,'b',21,ink,720);txt(174,775,'q',22,violet,700);
txt(117,891,'y',17,newer,700);txt(150,853,'y',17,newer,700);
rule(...F(twice),...F([twice[0],0]),line,1.5,'4 4');
txt(77,931,'direction of the measured move s →',17,muted,600);
box(386,721,586,96,'#eaf3f4');
txt(405,754,'Measured Part     2y  →  2s',22,newer,710);
note(405,785,'Two copies of the stored y match b along the last move.');
note(405,808,'The estimate maps that part, 2y, to a step of 2s.');
box(386,831,586,97,'#f2edf6');
txt(405,864,'Remaining Gradient     q = b − 2y',22,violet,710);
note(405,895,'Subtract those two copies from b. The purple remainder q');
note(405,918,'has no component along the measured move s.');
