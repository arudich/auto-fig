const ranks='A 2 3 4 5 6 7 8 9 10 J Q K'.split(' '), first=6, pocket=10;
const {red,teal,orange,neutral,black}=colors;
const card=(s,style='outline')=>[s,/[♦♥]/.test(s)?red:black,style];
const heart=i=>ranks[i-1]+'♥', table=['6♥','4♣','K♠','K♦'], hand=['6♥','10♥','K♦','4♣','K♠'];
const heading=(y,s)=>fig.text(36,y,s,25,black.ink,'start');
const note=(x,y,width,height,s,size=18,color)=>fig.textBox([x,y,width,height],s,{size,color,weight:700});
const divider=y=>fig.line([36,y],[964,y],'#cbd7d5');
const role=(y,name,title,tone)=>{
  fig.strip([36,y-16,154,32],[[name,tone,'solid']],{size:18});
  fig.text(209,y,title,25,black.ink,'start');
};
heading(20,'Which Heart Is in the Pocket?');
fig.strip([36,48,556,102],table.map(s=>card(s)),{size:25,captions:table.map((_,i)=>'Slot '+(i+1))});
fig.arrow([612,81],[657,81],teal.ink);
fig.strip([683,48,133,102],[['?',black,'solid']],{size:35,captions:['Pocket']});
divider(161);

role(192,'Player','Choose a Same-Suit Pair',black);
fig.strip([36,222,928,41],[['Five Cards, Four Suits   →   At Least One Suit Repeats',teal]],{size:22});
fig.strip([52,281,896,93],hand.map((s,i)=>card(s,i<2?'tint':'outline')),{
  size:24,brackets:[[0,1,'Pair the Hearts',teal]]
});
heading(397,'Add the Two Ranks');
fig.strip([36,420,928,84],[
  ['Even Sum\nPocket the Higher. Show the Lower in Slot 1.',teal],
  ['Odd Sum\nPocket the Lower. Show the Higher in Slot 1.',neutral]
],{size:20});
note(36,517,420,32,`This Hand: ${first} + ${pocket} = ${first+pocket} →`,22);
fig.strip([459,518,505,60],[card('10♥','tint'),card('6♥')],{
  captions:['Pocket the Higher','Show in Slot 1']
});
divider(593);

heading(622,'Which Cards Could Be in the Pocket?');
note(36,645,928,33,'6♥ in Slot 1 → Only the 12 Other Hearts Can Be in the Pocket.',22);
const ranges=[ranks.slice(0,5).map((_,i)=>i+1),ranks.slice(6).map((_,i)=>i+7)];
let eligible=0;
for(const [i,range] of ranges.entries()) {
  const [x,width]=i?[427,537]:[36,376], higher=Boolean(i);
  note(x,684,width,29,higher?'Higher Than 6♥':'Lower Than 6♥',22,teal.ink);
  note(x,718,width,56,higher?'A higher card goes in the pocket\nonly for an even sum.':
    'A lower card goes in the pocket\nonly for an odd sum.');
  const fits=r=>((r+first)%2===0)===higher;
  fig.strip([x,787,width,79],range.map(r=>fits(r)?card(heart(r),'tint'):[heart(r),neutral]),{
    size:21,captions:range.map(r=>fits(r)?'No. '+(++eligible):'')
  });
}
note(36,870,928,32,'Six Possible Pocket Cards, Numbered From Lowest to Highest.');
divider(916);

heading(947,'Encode the Candidate With the Last Three Slots');
note(36,973,273,45,'Rank the Other Three',20);
fig.strip([313,976,520,87],['K♠','K♦','4♣'].map(s=>card(s)),{
  size:25,captions:['1 · Highest','2 · Middle','3 · Lowest']
});
note(36,1070,928,28,'Break Rank Ties by Suit     ♠ > ♥ > ♦ > ♣      ·      K♠ Outranks K♦.',20);
const orders=['123','132','213','231','312','321'];
for (const [row,name] of ['Candidate','Slot Order'].entries()) {
  const y=1117+35*row;
  note(36,y,195,31,name,17);
  fig.strip([232,y,732,32],orders.map((order,i)=>
    [row?order.split('').join(' '):i+1,i===4?orange:neutral]),{size:20});
}
divider(1203);

role(1234,'Accomplice','Read the Four Slots',teal);
fig.strip([36,1277,534,99],table.map(s=>card(s,'tint')),{
  size:25,captions:['Same Suit','3 · Lowest','1 · Highest','2 · Middle']
});
note(600,1277,364,35,'3 1 2 → Fifth Candidate',24,orange.ink);
fig.strip([600,1324,364,49],[card('10♥','tint')],{size:29});
