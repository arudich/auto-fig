import {Plate} from './plates.js';
import {apply} from './scene.js';
import {checkPanelLayout} from './label-check.js';
import {snapshotPng} from './review-image.js';

const $=id=>document.getElementById(id);
const ARMS=['sol','claude'];
const NAMES={sol:'Sol',claude:'Claude'};
const status=text=>{$('status').textContent=text;};
async function api(path,data){
  const options=data?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}:{};
  const res=await fetch('/api/'+path,options);
  if(!res.ok){const body=await res.json().catch(()=>({}));throw Error(body.error||res.statusText);}
  return res;
}
const q=(room,revision)=>'room='+encodeURIComponent(room)+'&revision='+encodeURIComponent(revision);

let info,index=0;
const runs={sol:[],claude:[]},busy={sol:false,claude:false};
const columns=Object.fromEntries(ARMS.map(arm=>{
  const el=$('col-'+arm);
  return [arm,{el,svg:el.querySelector('svg'),select:el.querySelector('.runs'),meta:el.querySelector('.run-meta'),
    empty:el.querySelector('.empty'),button:el.querySelector('.draw-one'),retry:el.querySelector('.retry'),
    frame:el.querySelector('.figure-frame'),shown:null,issues:[]}];
}));
const current=()=>info.figures[index];

function seconds(ms){return ms==null?'—':(ms/1000).toFixed(1)+' s';}
function describe(run){
  if(!run)return '';
  const u=run.usage||{};
  const parts=[(run.replayOf?'offline renderer replay of a saved output · ':'')+run.model+(run.effort&&run.effort!=='default'?' · '+run.effort:''),
    run.state==='finished'?'finished':run.state==='failed'?'failed':run.state||'',
    'first panel '+seconds(run.firstPanelMs),'total '+seconds(run.totalMs)];
  if(u.input_tokens!=null)parts.push(u.input_tokens+' in / '+(u.output_tokens??'?')+' out tokens');
  if(run.rejected?.length)parts.push(run.rejected.length+' command'+(run.rejected.length>1?'s':'')+' rejected');
  if(run.fencesStripped)parts.push('code fences removed');
  return parts.filter(Boolean).join(' · ');
}

// Review Studio rejects a panel whose labels fail this check; record the same diagnostics here.
async function layoutIssues(commands){
  const panels=[...scenes(commands).values()].filter(p=>p.op==='panel'&&['vector','state-rows','frames','composition'].includes(p.kind));
  if(!panels.length)return [];
  const {images}=await (await api('render',{panels})).json();
  const issues=[];
  panels.forEach((command,i)=>{try{checkPanelLayout(command,images[i]);}catch(error){
    if(error?.message?.startsWith('Label layout:'))issues.push({command,message:error.message});}});
  return issues;
}
function needsRetry(run,issues){
  return !!run&&(run.state!=='finished'||!run.commands?.length||run.rejected?.length>0||issues.length>0);
}
function showRetry(arm){
  const col=columns[arm],run=col.shown;
  col.retry.hidden=!needsRetry(run,col.issues)||!ready(arm);
  col.retry.disabled=busy[arm];
  col.retry.textContent=(run?.rejected?.length||col.issues.length)?'Retry with layout guidance':'Retry drawing';
}

function scenes(commands){
  const scene=new Map();
  for(const command of commands||[]){try{apply(scene,command);}catch(error){console.warn(error);}}
  return scene;
}

async function show(arm,run){
  const col=columns[arm];
  col.shown=run||null;col.issues=[];
  col.meta.textContent=describe(run);
  col.meta.classList.toggle('error',run?.state==='failed');
  const scene=scenes(run?.commands);
  const has=[...scene.values()].some(p=>p.op==='panel');
  col.svg.hidden=!has;col.empty.hidden=has;
  const reason=run?.error||run?.rejected?.[0]?.message;
  col.empty.textContent=!run?'No attempt yet':reason?'No figure. '+reason:'No figure';
  if(run?.error&&has)col.meta.textContent+=' · '+run.error;
  if(has){
    col.plate=new Plate(col.svg);
    try{await col.plate.restore(scene,current().title);}
    catch(error){col.meta.textContent+=' · Render failed: '+error.message;}
    try{col.issues=await layoutIssues(run.commands);}catch(error){console.warn(error);}
    if(col.issues.length&&col.shown===run)col.meta.textContent+=' · Review Studio would reject this: '+col.issues[0].message;
  }
  showRetry(arm);
}

function fillRuns(arm){
  const col=columns[arm],live=runs[arm].filter(r=>!r.replayOf).map(r=>r.id);
  const when=run=>new Date(run.started).toLocaleString([], {month:'short',day:'numeric',hour:'numeric',minute:'2-digit'});
  const label=run=>run.replayOf?'Replay of attempt '+(live.indexOf(run.replayOf)+1):
    'Attempt '+(live.indexOf(run.id)+1)+(run.retryOf?' (retry with guidance)':'');
  col.select.replaceChildren(...runs[arm].map(run=>new Option(label(run)+' · '+when(run),run.id)).reverse());
  col.select.hidden=!runs[arm].length;
}

function renderList(){
  $('count').textContent='('+info.figures.length+')';
  $('approved').replaceChildren(...info.figures.map((f,i)=>{
    const li=document.createElement('li');
    const a=document.createElement('a');a.href='?'+q(f.room,f.revision);a.textContent=f.title;
    a.onclick=e=>{e.preventDefault();select(i);};
    if(i===index)a.setAttribute('aria-current','true');
    const marks=document.createElement('span');marks.className='marks';
    for(const arm of ARMS){
      const s=document.createElement('span');const run=f.runs[arm];
      s.className='mark '+(run?(run.state==='finished'&&run.commands?.length?'ok':run.commands?.length?'partial':'fail'):'none');
      s.title=NAMES[arm]+': '+(run?run.state:'not drawn');s.textContent=NAMES[arm][0];marks.append(s);
    }
    if(f.judgment){const j=document.createElement('span');j.className='mark judged';j.title='Judged: '+f.judgment.choice;j.textContent='✓';marks.append(j);}
    li.append(a,marks);return li;
  }));
}

async function select(i){
  index=(i+info.figures.length)%info.figures.length;
  const f=current();
  history.replaceState(null,'','?'+q(f.room,f.revision));
  renderList();
  $('title').textContent=f.title;
  $('question').textContent=f.question;
  $('dataNote').textContent=f.dataCase?', including the pinned dataset “'+f.dataCase+'”':'';
  $('approvedImg').src='/api/reviews?room='+encodeURIComponent(f.room)+'&image='+encodeURIComponent(f.revision);
  $('approvedMeta').textContent=f.model+' · approved '+new Date(f.decided).toLocaleDateString();
  $('judgmentStatus').textContent=f.judgment?'Last judgment: '+f.judgment.choice:'';
  $('judgment').reset();
  const data=await (await api('compare/runs?'+q(f.room,f.revision))).json();
  for(const arm of ARMS){
    runs[arm]=data.runs.filter(r=>r.arm===arm);
    fillRuns(arm);
    if(!busy[arm])await show(arm,runs[arm].at(-1));
  }
  updateButtons();
}

function ready(arm){return arm==='sol'?info.chatgpt:info.claude.connected;}
function updateButtons(){
  for(const arm of ARMS){
    columns[arm].button.disabled=busy[arm]||!ready(arm);
    columns[arm].button.textContent=busy[arm]?'Drawing…':runs[arm].length?'Draw again':'Draw';
    showRetry(arm);
  }
  $('drawBoth').disabled=ARMS.some(a=>busy[a])||!ARMS.some(ready);
}

async function draw(arm,retry=false){
  const f=current(),col=columns[arm];
  const retryOf=retry?col.shown?.id:undefined,layoutIssues=retry?col.issues.map(({command,message})=>({command,message})):undefined;
  busy[arm]=true;updateButtons();
  col.svg.hidden=true;col.empty.hidden=false;col.empty.textContent=NAMES[arm]+' is thinking…';
  col.meta.classList.remove('error');col.meta.textContent='';
  const scene=new Map(),warnings=[];
  const plate=col.plate=new Plate(col.svg);
  let saved=null;
  try{
    const res=await api('compare/draw',{arm,room:f.room,revision:f.revision,effort:$('effort').value,
      model:arm==='claude'?$('claudeModel').value.trim()||undefined:undefined,retryOf,layoutIssues});
    const reader=res.body.pipeThrough(new TextDecoderStream()).getReader();
    let tail='';
    while(true){
      const part=await reader.read();
      tail+=part.value||'';
      const lines=tail.split('\n');tail=part.done?'':lines.pop();
      for(const line of lines.filter(s=>s.trim())){
        const event=JSON.parse(line);
        if(f!==current()&&event.type!=='saved')continue;
        if(event.type==='modelText')col.empty.textContent=NAMES[arm]+' is writing the drawing…';
        if(event.type==='error')col.meta.textContent='Error: '+event.message;
        if(event.type==='command'){
          try{checkPanelLayout(event.command,event.svg);}
          catch(error){if(error?.message?.startsWith('Label layout:'))warnings.push({command:event.command,message:error.message});}
          const next=new Map(scene);
          try{if(!apply(next,event.command))continue;}catch(error){console.warn(error);continue;}
          await plate.update(next,f.title,event.command,event.svg);
          scene.clear();for(const [k,v] of next)scene.set(k,v);
          col.svg.hidden=false;col.empty.hidden=true;
        }
        if(event.type==='saved')saved=event.run;
      }
      if(part.done)break;
    }
  }catch(error){
    col.empty.textContent='No figure: '+error.message;col.meta.textContent='';
  }finally{
    busy[arm]=false;
  }
  if(saved){
    if(scene.size&&f===current()){
      try{await api('compare/snapshot',{room:f.room,revision:f.revision,run:saved.id,png:await snapshotPng(plate)});saved.hasPng=true;}
      catch(error){console.warn('Snapshot not saved',error);}
    }
    f.runs[arm]=saved;
    if(f===current()){
      runs[arm].push(saved);fillRuns(arm);
      col.shown=saved;col.issues=warnings;
      col.meta.textContent=describe(saved)+(saved.error?' · '+saved.error:'')+(warnings.length?' · Review Studio would reject this: '+warnings[0].message:'');
      col.meta.classList.toggle('error',saved.state==='failed');
      const reason=saved.error||saved.rejected?.[0]?.message;
      if(!scene.size)col.empty.textContent='No figure'+(reason?'. '+reason:'');
    }
  }
  renderList();updateButtons();
}

function zoom(node){
  const body=$('zoomBody');body.replaceChildren(node.cloneNode(true));
  body.firstChild.removeAttribute('hidden');$('zoom').showModal();
}

async function refreshConnections(){
  const fresh=await (await api('compare/approved')).json();
  info.chatgpt=fresh.chatgpt;info.claude=fresh.claude;
  $('chatgptState').textContent=info.chatgpt?'connected':'not connected';
  $('chatgptConnect').hidden=!!info.chatgpt;
  $('claudeState').textContent=info.claude.connected?'key '+info.claude.hint+(info.claude.source==='environment'?' (from ANTHROPIC_API_KEY)':''):'no API key';
  $('claudeKeyForm').hidden=info.claude.connected;
  $('claudeDisconnect').hidden=!info.claude.connected||info.claude.source==='environment';
  updateButtons();
}

async function start(){
  info=await (await api('compare/approved')).json();
  $('solModel').textContent=info.solModel;
  $('claudeModel').value=info.claudeModel;
  $('effort').replaceChildren(...info.efforts.map(e=>new Option(e,e,e===info.defaultEffort,e===info.defaultEffort)));
  await refreshConnections();
  if(!info.figures.length){$('title').textContent='No slide-ready figures yet';return;}
  const p=new URLSearchParams(location.search);
  const found=info.figures.findIndex(f=>f.room===p.get('room')&&f.revision===p.get('revision'));
  await select(found<0?0:found);
}

for(const arm of ARMS){
  const col=columns[arm];
  col.button.onclick=()=>draw(arm);
  col.retry.onclick=()=>draw(arm,true);
  col.select.onchange=()=>show(arm,runs[arm].find(r=>r.id===col.select.value));
  col.frame.onclick=()=>{if(!col.svg.hidden)zoom(col.svg);};
}
$('drawBoth').onclick=()=>{for(const arm of ARMS)if(ready(arm)&&!busy[arm])draw(arm);};
$('prev').onclick=()=>select(index-1);
$('next').onclick=()=>select(index+1);
$('approvedFrame').onclick=()=>zoom($('approvedImg'));
$('closeZoom').onclick=()=>$('zoom').close();
$('zoom').onclick=e=>{if(e.target===$('zoom'))$('zoom').close();};
$('chatgptConnect').onclick=async()=>{
  try{window.open((await (await api('login',{})).json()).url,'_blank');status('Finish connecting ChatGPT in the new tab, then return here.');
    const timer=setInterval(async()=>{await refreshConnections();if(info.chatgpt){clearInterval(timer);status('ChatGPT connected.');}},3000);}
  catch(error){status(error.message);}
};
$('claudeKeyForm').onsubmit=async e=>{
  e.preventDefault();status('Checking the key with the Claude API…');
  try{await api('compare/claude-key',{key:$('claudeKey').value});$('claudeKey').value='';status('Claude key saved.');await refreshConnections();}
  catch(error){status(error.message);}
};
$('claudeDisconnect').onclick=async()=>{await api('compare/claude-disconnect',{});status('Claude key removed.');await refreshConnections();};
$('judgment').onsubmit=async e=>{
  e.preventDefault();
  const f=current(),choice=new FormData($('judgment')).get('choice');
  if(!choice){$('judgmentStatus').textContent='Choose one option first.';return;}
  const shown=Object.fromEntries(ARMS.map(a=>[a,columns[a].select.value||null]));
  try{
    f.judgment=await (await api('compare/judge',{room:f.room,revision:f.revision,choice,note:$('note').value,runs:shown})).json();
    $('judgmentStatus').textContent='Saved: '+choice;renderList();
  }catch(error){$('judgmentStatus').textContent=error.message;}
};
document.addEventListener('keydown',e=>{
  if(e.target.closest('input,textarea,select')||$('zoom').open)return;
  if(e.key==='ArrowRight')select(index+1);
  if(e.key==='ArrowLeft')select(index-1);
});
start().catch(error=>status('Could not load the comparison: '+error.message));
