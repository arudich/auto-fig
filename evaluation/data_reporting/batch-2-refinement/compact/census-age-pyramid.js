const {ages,maleThousands:m,femaleThousands:f}=data.dataset;
const peak=m.reduce((best,v,i)=>v+f[i]>m[best]+f[best]?i:best,0), last=ages.length-1;
const fmt=n=>n.toLocaleString('en-US'), gold='#80531b';
fig.text(w/2,27,'U.S. Estimates on April 1, 2020 · Census Bureau Middle Series',18);
const chart=fig.mirrorBars([162,56,676,514],{rows:ages,left:m,right:f,
  labels:['Male','Female'],rowLabel:'Age',valueLabel:'Population (Thousands)',focus:[last,peak]});
const [px,py]=chart.at(peak,m[peak],'left');
fig.textBox([20,py-48,130,82],`Age ${ages[peak]}\n${fmt(m[peak]+f[peak])} thousand\nMale + female`,{color:gold,size:15});
fig.line([143,py],[px-4,py],gold,1.5);
const [ux,uy]=chart.at(last,f[last]);
fig.line([ux+3,uy],[699,uy],'#9aabb5',1.5);
fig.textBox([704,uy+5,273,68],`At Age ${ages[last]}\n${fmt(f[last])} thousand female\n${fmt(m[last])} thousand male`,{size:15});
