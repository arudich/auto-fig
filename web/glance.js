// Blind glance test: show one figure with its source hidden and record the reader's first impression out of 5 with an optional note.
const $=id=>document.getElementById(id);
const query=new URLSearchParams(location.search);
let deck, index=0, began=0, waiting=false, chosen=0;

async function load(study){
  const data=await (await fetch('api/ablation/glance'+(study?'?study='+encodeURIComponent(study):''))).json();
  if(data.error){$('count').textContent=data.error;return;}
  history.replaceState(null,'',`?study=${encodeURIComponent(data.study)}`);
  $('study').replaceChildren(...data.studies.map(s=>Object.assign(document.createElement('option'),{value:s,textContent:s,selected:s===data.study})));
  deck={study:data.study,runs:data.runs.map(run=>[Math.random(),run]).sort((a,b)=>a[0]-b[0]).map(pair=>pair[1])};
  index=0;
  $('count').textContent=`${deck.runs.length} figures to score, ${data.scored} already scored.`;
  $('results').href=$('back').href='ablation.html?study='+encodeURIComponent(data.study);
  $('intro').hidden=false;$('stage').hidden=true;$('done').hidden=deck.runs.length>0;$('start').hidden=!deck.runs.length;
  $('progress').textContent='';
}

async function show(){
  if(index>=deck.runs.length){$('stage').hidden=true;$('done').hidden=false;$('progress').textContent='';return;}
  $('progress').textContent=`${index+1} of ${deck.runs.length}`;
  const shot=$('shot');
  $('answer').hidden=true;shot.hidden=true;$('cue').hidden=false;$('cue').textContent='Loading';
  const loaded=new Promise(done=>{shot.onload=shot.onerror=done;setTimeout(done,10000);});
  shot.src=`api/ablation/png?study=${encodeURIComponent(deck.study)}&run=${encodeURIComponent(deck.runs[index])}`;
  await loaded;
  // The figure stays up. The reader judges the first impression and answers when ready.
  $('cue').hidden=true;shot.hidden=false;$('answer').hidden=false;began=performance.now();waiting=true;
  $('note').value='';choose(0);
}

function choose(value){
  chosen=value;$('next').disabled=!value;
  document.querySelectorAll('[data-score]').forEach(button=>button.classList.toggle('picked',Number(button.dataset.score)===value));
  if(value)$('note').focus();
}

async function save(){
  if(!waiting||!chosen)return;
  waiting=false;
  const reply=await (await fetch('api/ablation/glance',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({study:deck.study,run:deck.runs[index],score:chosen,note:$('note').value,viewedMs:performance.now()-began})})).json();
  if(reply.error){$('cue').hidden=false;$('cue').textContent=reply.error;waiting=true;return;}
  index++;show();
}

$('start').onclick=()=>{$('intro').hidden=true;$('stage').hidden=false;show();};
$('study').onchange=()=>load($('study').value);
document.querySelectorAll('[data-score]').forEach(button=>button.onclick=()=>choose(Number(button.dataset.score)));
$('next').onclick=save;
addEventListener('keydown',event=>{
  if($('stage').hidden||!waiting)return;
  if(event.key==='Enter'&&!event.shiftKey){event.preventDefault();save();return;}
  // A digit chooses the score unless the reader is already writing the note.
  const writing=document.activeElement===$('note')&&$('note').value!=='';
  if(!writing&&['1','2','3','4','5'].includes(event.key)){event.preventDefault();choose(Number(event.key));}
});
load(query.get('study'));
