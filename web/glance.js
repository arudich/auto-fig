// Blind glance test: show one figure with its source hidden and record the reader's first impression out of 5 with an optional note.
import {dictationControls} from './dictation.js';
const $=id=>document.getElementById(id);
// The same dictation the review studio uses: spoken words go into the note.
const make=(tag,text='',cls='')=>{const el=document.createElement(tag);el.textContent=text;if(cls)el.className=cls;return el;};
const status=text=>{$('status').textContent=text;};
async function api(path,data){
  const res=await fetch('/api/'+path,data?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}:{});
  if(!res.ok){const body=await res.json().catch(()=>({}));throw Error(body.error||res.statusText);}
  return res;
}
const {finishDictation,addMicrophone}=dictationControls(make,api,status);
const query=new URLSearchParams(location.search);
let deck, index=0, began=0, waiting=false, chosen=0, micOn=false, scale=1;
const SCALES=[1,1.5,2,3];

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
  $('answer').hidden=true;shot.hidden=true;$('magnify').hidden=true;magnify(false);$('cue').hidden=false;$('cue').textContent='Loading';
  const loaded=new Promise(done=>{shot.onload=shot.onerror=done;setTimeout(done,10000);});
  shot.src=`api/ablation/png?study=${encodeURIComponent(deck.study)}&run=${encodeURIComponent(deck.runs[index])}`;
  await loaded;
  // The figure stays up. The reader judges the first impression and answers when ready.
  $('cue').hidden=true;shot.hidden=false;$('answer').hidden=false;$('magnify').hidden=false;began=performance.now();waiting=true;
  // The note gives up the keyboard, so a digit scores this figure even while dictated words arrive.
  $('note').value='';$('note').blur();status('');choose(0);
  // Dictation that was on for the last figure starts again for this one.
  if(micOn&&$('dictate').getAttribute('aria-pressed')!=='true')$('dictate').click();
}

// Magnify: the figure at the width of the window, or larger, in a view that scrolls.
function magnify(open){
  if(open&&$('shot').hidden)return;
  $('magnified').hidden=!open;document.body.classList.toggle('magnifying',open);
  if(!open)return;
  $('magshot').src=$('shot').src;resize(0);$('magscroll').scrollTo(0,0);$('magclose').focus();
}
function resize(step){
  scale=SCALES[Math.max(0,Math.min(SCALES.length-1,SCALES.indexOf(scale)+step))];
  $('magshot').style.width=`calc(${scale} * (100vw - 48px))`;
  $('maglevel').textContent=scale===1?'Window width':`${scale}× window width`;
}

function choose(value){
  chosen=value;$('next').disabled=!value;
  document.querySelectorAll('[data-score]').forEach(button=>button.classList.toggle('picked',Number(button.dataset.score)===value));
  if(value)$('note').focus();
}

async function save(){
  if(!waiting||!chosen)return;
  waiting=false;
  // Words still on their way from the microphone join this figure's note, not the next one.
  micOn=$('dictate').getAttribute('aria-pressed')==='true';
  finishDictation($('note'));
  const reply=await (await fetch('api/ablation/glance',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({study:deck.study,run:deck.runs[index],score:chosen,note:$('note').value,viewedMs:performance.now()-began})})).json();
  if(reply.error){$('cue').hidden=false;$('cue').textContent=reply.error;waiting=true;return;}
  index++;show();
}

$('start').onclick=()=>{$('intro').hidden=true;$('stage').hidden=false;show();};
$('study').onchange=()=>load($('study').value);
document.querySelectorAll('[data-score]').forEach(button=>button.onclick=()=>choose(Number(button.dataset.score)));
$('next').onclick=save;
addMicrophone($('note'),$('micActions'),'Glance note');
document.querySelector('#micActions .dictate').id='dictate';
$('shot').onclick=$('magnify').onclick=()=>magnify(true);
$('magclose').onclick=$('magshot').onclick=()=>magnify(false);
$('magin').onclick=()=>resize(1);$('magout').onclick=()=>resize(-1);
addEventListener('pagehide',()=>finishDictation());
addEventListener('keydown',event=>{
  const writing=document.activeElement===$('note')&&$('note').value!=='';
  if(!$('magnified').hidden){
    // While the figure is magnified the keys move the view. They do not score or save.
    if(event.key==='Escape'||event.key.toLowerCase()==='z')magnify(false);
    else if(event.key==='+'||event.key==='=')resize(1);
    else if(event.key==='-'||event.key==='−')resize(-1);
    else return;
    event.preventDefault();return;
  }
  if($('stage').hidden||!waiting)return;
  if(event.key.toLowerCase()==='z'&&!writing&&!event.metaKey&&!event.ctrlKey){event.preventDefault();magnify(true);return;}
  if(event.key==='Enter'&&!event.shiftKey){event.preventDefault();save();return;}
  // A digit chooses the score unless the reader is already writing the note.
  if(!writing&&['1','2','3','4','5'].includes(event.key)){event.preventDefault();choose(Number(event.key));}
});
load(query.get('study'));
