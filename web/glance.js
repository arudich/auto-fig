// Timed, blind glance test: show one figure briefly, hide it, then record a 1–3 score.
const $=id=>document.getElementById(id);
const query=new URLSearchParams(location.search);
const shownFor=Math.min(3000,Math.max(1000,Number(query.get('ms'))||2000));
let deck, index=0, shownMs=0, waiting=false;

async function load(study){
  const data=await (await fetch('api/ablation/glance'+(study?'?study='+encodeURIComponent(study):''))).json();
  if(data.error){$('count').textContent=data.error;return;}
  history.replaceState(null,'',`?study=${encodeURIComponent(data.study)}`+(query.get('ms')?`&ms=${shownFor}`:''));
  $('study').replaceChildren(...data.studies.map(s=>Object.assign(document.createElement('option'),{value:s,textContent:s,selected:s===data.study})));
  deck={study:data.study,runs:data.runs.map(run=>[Math.random(),run]).sort((a,b)=>a[0]-b[0]).map(pair=>pair[1])};
  index=0;
  $('seconds').textContent=(shownFor/1000).toString();
  $('count').textContent=`${deck.runs.length} figures to score, ${data.scored} already scored.`;
  $('results').href=$('back').href='ablation.html?study='+encodeURIComponent(data.study);
  $('intro').hidden=false;$('stage').hidden=true;$('done').hidden=deck.runs.length>0;$('start').hidden=!deck.runs.length;
  $('progress').textContent='';
}

async function show(){
  if(index>=deck.runs.length){$('stage').hidden=true;$('done').hidden=false;$('progress').textContent='';return;}
  $('progress').textContent=`${index+1} of ${deck.runs.length}`;
  $('answer').hidden=true;$('shot').hidden=true;$('cue').hidden=false;$('cue').textContent='Get ready';
  // Load the picture while it is still hidden, so the look lasts the stated time.
  const shot=$('shot');
  const loaded=new Promise(done=>{shot.onload=shot.onerror=done;setTimeout(done,10000);});
  shot.src=`api/ablation/png?study=${encodeURIComponent(deck.study)}&run=${encodeURIComponent(deck.runs[index])}`;
  await Promise.all([loaded,new Promise(done=>setTimeout(done,700))]);
  $('cue').hidden=true;shot.hidden=false;
  const began=performance.now();
  await new Promise(done=>setTimeout(done,shownFor));
  shownMs=performance.now()-began;
  $('shot').hidden=true;$('shot').removeAttribute('src');$('answer').hidden=false;waiting=true;
}

async function score(value){
  if(!waiting)return;
  waiting=false;
  const reply=await (await fetch('api/ablation/glance',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({study:deck.study,run:deck.runs[index],score:value,shownMs})})).json();
  if(reply.error){$('cue').hidden=false;$('cue').textContent=reply.error;waiting=true;return;}
  index++;show();
}

$('start').onclick=()=>{$('intro').hidden=true;$('stage').hidden=false;show();};
$('study').onchange=()=>load($('study').value);
document.querySelectorAll('[data-score]').forEach(button=>button.onclick=()=>score(Number(button.dataset.score)));
addEventListener('keydown',event=>{if(['1','2','3'].includes(event.key))score(Number(event.key));});
load(query.get('study'));
