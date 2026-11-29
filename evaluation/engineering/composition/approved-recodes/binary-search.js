const values=[4,9,13,18,22,27,31,35,43,48,62,68,74,85,97], target=62;
const {teal,orange,neutral}=colors, left=132, span=558, total=values.length;
const label=(x,y,s,size=18,color,align='start')=>fig.text(x,y,s,size,color,align);
const rule=y=>fig.line([36,y],[690,y],'#d6e1df');
fig.strip([804,0,160,34],[['Find '+target,orange]],{size:22});
label(36,30,'Binary Search',24);
label(230,31,'Start With All '+total+' Sorted Values',17);
label(530,31,'■  Check the Middle Value',15,orange.ink);

let lo=0, hi=total-1, checks=0, sizes=[];
while (lo<=hi) {
  const mid=(lo+hi)>>1, guess=values[mid], y=57+checks*77;
  const keep=i=>guess<target ? i>mid : guess>target && i<mid;
  const remaining=values.slice(lo,hi+1);
  const cells=remaining.map((v,i)=>i+lo===mid ? [v,orange,'solid'] : keep(i+lo) ? [v,teal] : v);
  const relation=guess<target ? 'larger' : 'smaller';
  const brackets=guess===target ? [] : [[guess<target?mid-lo+1:0,guess<target?hi-lo:mid-lo-1,`${target} is ${relation} than ${guess}`,teal]];
  label(36,y+17,'Check '+(++checks),16);
  sizes.push(cells.length);
  fig.strip([left,y,span,brackets.length?76:30],cells,{columns:total,brackets});
  if (guess===target) break;
  if (guess<target) lo=mid+1; else hi=mid-1;
}
label(left+span/2,338,sizes.join(' → ')+' Candidates',19,teal.ink,'middle');
rule(358);
label(36,387,'Linear Search',24);
const stop=values.indexOf(target);
fig.strip([left,408,span,78],values.map((v,i)=>i===stop?[v,orange,'solid']:i<stop?[v,colors.blue]:v),{
  brackets:[[0,stop-1,`All ${stop} Checked Before ${target}`,neutral]]
});

fig.rect({x:719,y:56,width:245,height:420,rx:8,fill:'#f1f5f4'});
label(740,85,'Search Cost',25);
for (const [i,[name,count,runtime]] of [['Binary Search',checks,'O(log n)'],['Linear Search',stop+1,'O(n)']].entries()) {
  const y=121+173*i;
  if (i) fig.line([740,y-20],[943,y-20],'#cad7d4');
  label(740,y,name,20);
  fig.strip([740,y+20,202,33],[['Found on Check '+count,orange]],{size:19});
  for(let j=0;j<total;j++) fig.rect({x:740+j*13.6,y:y+63,width:10.3,height:6,rx:2,
    fill:j<count?orange.ink:'#d6e1df'});
  label(740,y+90,'Worst-Case Time',16);
  label(740,y+122,runtime,31);
}
