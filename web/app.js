import {checkPanelLayout} from './label-check.js';
import {saveExport,saveFigure} from './project-exports.js';
import {apply,Renderer} from './scene.js';
import {Plate} from './plates.js';
import {icons,icon} from './icons.js';
import {microphone} from './transcription.js';
import {newRun,repository} from './store.js';
icons();
const $=id=>document.getElementById(id), body=$('dialog-body'), dialog=$('dialog');
const names={codex:'Codex App Server',direct:'ChatGPT · Direct Responses',ollama:'Ollama', 'user-key':'User API key',managed:'Application API key'};
let archive=repository.read(), run, scene=new Map(), busy=false, replaying=false, pending=[],connected=false;
let provider=localStorage.getItem('autofig.provider')||'direct';
const render=new Renderer($('drawing'));
const plate=new Plate($('sheet'));
function plateMode(on,size=scene.size){
  $('paper').classList.toggle('plate-mode',on);$('sheet-frame').hidden=!on;$('exports').hidden=!on;$('grid').hidden=on;
  $('unit').textContent=on?(size===1?'panel':'panels'):'objects';
}
for(const [id,format] of [['download','svg'],['png','png']])$(id).onclick=()=>saveFigure(plate,run.title,format).then(status).catch(err=>status(err.message));
const status=msg=>$('activity').textContent=msg;
function el(tag,cls,value){
  const n=document.createElement(tag);if(cls)n.className=cls;if(value!==undefined)n.textContent=value;return n;
}
function button(text,fn,cls='secondary'){const b=el('button',cls,text);b.onclick=fn;return b;}
function save(){
  archive.current=run.id;
  try{repository.save(archive);$('saved').textContent='Saved locally';}catch{$('saved').textContent='Local storage full or unavailable';}
}
let saveTimer;
function scheduleSave(){if(!saveTimer)saveTimer=setTimeout(()=>{saveTimer=null;save();},200);}
window.addEventListener('pagehide',()=>{if(run)save();});
function time(ms){const s=Math.floor(ms/1000);return [Math.floor(s/60),s%60].map(t=>String(t).padStart(2,'0')).join(':');}
function showEntry(e,index){
  const row=el('div','entry');const tm=el('time','',time(e.at));const head=el('div','entry-head');
  const play=button('Run item',()=>runItem(index,play,sub),'entry-run');
  play.setAttribute('aria-label','Run item '+(index+1));play.title='Generate a fresh figure from this passage here';
  play.onpointerenter=play.onfocus=prepareItem;
  const actions=el('span','entry-actions');
  {
    const show=button('Show saved',()=>{if(readyToSwitch())selectItem(index);},'entry-run');
    show.hidden=!savedItem(index).commands.length;show.setAttribute('aria-label','Show saved figure for item '+(index+1));actions.append(show);
  }
  actions.append(play);head.append(tm,actions);row.append(head,el('p','',e.text));
  const sub=el('small','',e.error||(['queued','running'].includes(e.state)?'Interrupted update':''));row.append(sub);$('entries').append(row);return sub;
}
const meterDefs=[['transcription','Transcription','ms'],['output','First model text','ms'],['first','First command','ms'],['visible','First visible change','ms'],['render','Panel render','ms'],['rate','Generation','chars/s'],['e2e','End-to-end','ms']];
function metrics(m={}){
  $('metrics').replaceChildren(...meterDefs.map(([key,name,unit])=>{const d=el('div','metric');
    d.append(el('label','',name),el('strong','',m[key]==null?'—':Math.round(m[key]).toLocaleString()),el('small','',unit));return d;}));
}
function title(){for(const id of ['title','figure-title'])$(id).textContent=run.title;
  $('run-kind').textContent=run.fixture?'EXAMPLE SESSION':'CURRENT SESSION';}
function openRun(r){
  run=r;$('replay').disabled=!(r.entries.length||r.replay?.passages.length)||replaying;scene=new Map();$('entries').replaceChildren();title();
  for(const [index,e] of r.entries.entries())showEntry(e,index);
  const result=r.entries[r.activeItem]?savedItem(r.activeItem):null;
  const entries=result?[result]:r.entries;
  for(const e of entries){
    if(e.baseScene)scene=new Map(e.baseScene.map(p=>[p.id,p]));
    for(const c of e.commands)apply(scene,c);
  }
  markItem(result?r.activeItem:null);
  displayScene(scene);
  zoom(1);metrics(result?.metrics??run.metrics);
  if(!r.entries.length)$('entries').append(el('p','hint','Speak or type to start your transcript.'));
  save();status(r.fixture?'Recorded example':'Ready for input');
}
function markItem(index){
  Array.from($('entries').children).forEach((row,i)=>row.classList.toggle('selected-item',i===index));
}
function displayScene(view){
  const panels=[...view.values()].some(p=>p.op==='panel');
  plateMode(panels,view.size);
  if(panels)plate.restore(view,run.title).catch(err=>status(err.message));
  else {plate.revision++;render.restore(view);}
  $('count').textContent=view.size;
}
function zoom(z){render.scale(z);$('sheet').style.width=(render.zoom*100)+'%';$('zoom').textContent=Math.round(render.zoom*100)+'%';}
$('smaller').onclick=()=>zoom(render.zoom-.1);$('larger').onclick=()=>zoom(render.zoom+.1);$('fit').onclick=()=>zoom(1);
$('grid').onclick=()=>{const active=$('paper').classList.toggle('grid');$('grid').classList.toggle('on',active);$('grid').setAttribute('aria-pressed',active);};
const samples=await (await fetch('./examples.json')).json();
const installingSamples=!archive.runs.some(r=>r.fixture&&r.sample===samples[0].sample);
for(const sample of [...samples].reverse()){
  const fixture=archive.runs.find(r=>r.sample===sample.sample&&r.fixture);
  if(fixture)Object.assign(fixture,sample);
  else
    archive.runs.unshift({...newRun(sample.title),...sample});
}
const savedRun=archive.runs.find(r=>r.id===archive.current);
const previous=archive.runs.find(r=>r.id===savedRun?.replay?.parentId)??savedRun;
const requestedSample=new URLSearchParams(location.search).get('sample');
const requested=archive.runs.find(r=>requestedSample&&r.fixture&&r.sample===requestedSample);
openRun(requested??(previous&&!(installingSamples&&previous.fixture&&!previous.sample)?previous:archive.runs[0]));
function modal(title){$('dialog-title').textContent=title;body.replaceChildren();if(!dialog.open)dialog.showModal();}
$('close').onclick=()=>dialog.close();dialog.onclick=e=>{if(e.target===dialog)dialog.close();};
$('studio').onclick=()=>{dialog.close();$('input').focus();};
const mic=microphone({onFinal:(t,m)=>enqueue(t,m),onInterim:t=>$('interim').textContent=t,
  onState:on=>{$('mic').innerHTML=icon(on?'stop':'mic')+'<span>'+(on?'Stop microphone':'Start microphone')+'</span>';},
  onError:status});
function readyToSwitch(){if(busy||pending.length||replaying||mic.active){status('Finish the current update and stop the microphone before switching sessions.');return false;}return true;}
function startRun(name){const r=newRun(name);archive.runs.unshift(r);openRun(r);
  if(provider==='codex'&&connected)api('prepare',{session:r.id}).catch(()=>{ /* The first turn retries setup. */ });
  return r;}
$('new').onclick=()=>{if(!readyToSwitch())return;modal('New session');const f=el('form'),label=el('label','field','Session name'),input=el('input');input.placeholder='Untitled session';input.maxLength=100;label.append(input);f.append(label,button('Create session',()=>{},'primary'));f.onsubmit=e=>{e.preventDefault();startRun(input.value.trim()||'Untitled session');dialog.close();$('input').focus();};body.append(f);input.focus();};
const preparedItems=new Set();
function prepareItem(){
  if(provider!=='codex'||!connected||preparedItems.has(run.id))return;
  const id=run.id;preparedItems.add(id);
  api('prepare',{session:id}).catch(()=>preparedItems.delete(id));
}
function savedItem(index){
  const entry=run.entries[index];
  return run.itemResults?.[index]??{commands:entry.commands.filter(c=>c.op==='panel'),metrics:entry.metrics};
}
function selectItem(index){
  const saved=savedItem(index);
  scene=new Map();
  for(const c of saved.commands)apply(scene,c);
  run.activeItem=index;markItem(index);displayScene(scene);metrics(saved.metrics);
  save();status(scene.size?'Showing saved figure':'No saved figure for this item');
}
async function runItem(index,play,sub){
  if(!readyToSwitch())return;
  const start=performance.now(),source=run.entries[index];
  replaying=true;play.disabled=true;play.textContent='Running…';
  try{
    if(!await authorized())return;
    selectItem(index);
    const message=scene.size?'Saved figure · generating a fresh result…':'Generating this item…';
    const result={text:source.text,at:source.at,commands:[],provider};
    const fresh=new Map();
    const ok=await processPassage({e:result,sub,meta:{start},itemScene:fresh,message});
    if(result.metrics.visible!=null){
      // A complete panel may already be on screen when a later command fails.
      run.itemResults??={};run.itemResults[index]=result;scene=fresh;
      play.parentElement.firstElementChild.hidden=false;
      if(!ok){
        scene=new Map();for(const c of result.commands)apply(scene,c);
        displayScene(scene);
      }
      if(ok){
        const seconds=(result.metrics.e2e/1000).toFixed(1);
        sub.textContent='Fresh figure in '+seconds+' s';
      }else sub.textContent='Partial figure · '+result.error;
      save();
    }else{
      // Keep this item's preview for empty turns, failed renders, and early disconnects.
      displayScene(scene);
      if(ok)sub.textContent=scene.size?'No change · saved figure shown':'No figure needed';
    }
  }finally{
    play.disabled=false;play.textContent='Run item';replaying=false;
  }
}
async function runTranscript(source){
  if(!readyToSwitch())return;
  const passages=source.replay?.passages??source.entries.map(({text,at})=>({text,at}));
  if(!passages.length)return;
  replaying=true;
  const replayButton=$('replay'),caption=replayButton.querySelector('span');
  replayButton.disabled=true;
  try{
    if(!await authorized())return;
    if(dialog.open)dialog.close();
    const sourceId=source.replay?.sourceId??source.id;
    const sourceTitle=source.replay?.sourceTitle??source.title;
    const iteration=1+Math.max(0,...archive.runs.filter(r=>r.replay?.sourceId===sourceId).map(r=>r.replay.iteration));
    const next=startRun(sourceTitle+' · run '+iteration);
    next.replay={sourceId,sourceTitle,iteration,passages};save();
    for(const [index,p] of passages.entries()){
      caption.textContent='Running '+(index+1)+' of '+passages.length;
      if(!await turn(p.text,{start:performance.now(),at:p.at}))return;
    }
    status(passages.length===1?'Item complete':'Transcript complete · '+passages.length+' passages');
  }finally{
    replaying=false;caption.textContent='Run transcript';replayButton.disabled=!(run.entries.length||run.replay?.passages.length);drain();
  }
}
$('replay').onclick=()=>runTranscript(run);
$('library').onclick=()=>{modal('Session library');
  for(const r of archive.runs){
    const row=el('div','row');const info=el('strong','',r.title);info.title=r.entries.length+' passages';
    row.append(info,button('Open',()=>{if(!readyToSwitch())return;openRun(r);dialog.close();}),
      button('Run transcript',()=>runTranscript(r)));body.append(row);}
  const files=el('div','row');
  files.append(button('Export current run',async()=>{
    const feedback=el('p','hint','Saving…');body.append(feedback);
    try{feedback.textContent=await saveExport({kind:'run',title:run.title,payload:{version:1,run}});}
    catch(err){feedback.textContent=err.message;}
  }),button('Import transcript',()=>file.click()));
  const file=el('input');file.type='file';file.accept='.json,application/json';file.hidden=true;
  file.onchange=async()=>{try{
    if(!readyToSwitch()||!file.files.length)return;
    if(file.files[0].size>2000000)throw Error('Choose a transcript file smaller than 2 MB.');
    const json=JSON.parse(await file.files[0].text()),src=json.run;
    if(json.version!==1||!Array.isArray(src?.entries)||!src.entries.every(e=>typeof e.text==='string'&&e.text.length<=12000))throw Error('Choose an exported session JSON file.');
    const imported=newRun(String(src.title||'Imported transcript').slice(0,100));imported.entries=src.entries.map(e=>({text:e.text,at:Math.max(0,Number(e.at)||0),commands:[]}));
    archive.runs.unshift(imported);openRun(imported);dialog.close();status('Transcript imported. Choose Run transcript to draw it.');
  }catch(e){body.append(el('p','hint',e.message));}};
  body.append(files,file);
  body.append(el('p','hint','Open restores the saved figure. Run transcript draws a new version from the same passages using the selected provider.'));
};
$('log').onclick=()=>{modal('Drawing commands');const pre=el('pre');const visible=run.activeItem!=null?savedItem(run.activeItem):null;pre.textContent=(visible?[visible]:run.entries).flatMap(e=>e.commands.map(c=>JSON.stringify(c))).join('\n')||'Commands will appear here as the figure develops.';body.append(pre);};
async function api(path,data){
  const res=await fetch('/api/'+path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
  if(!res.ok){let m;try{m=(await res.json()).error;}catch{}throw Error(m||'Local server returned '+res.status);}
  return res;
}
async function sync(){
  const res=await fetch('/api/status');if(!res.ok)throw Error('Local server unavailable');
  const s=await res.json();connected=s.connected;
  $('plan-usage').hidden=!(connected&&isPlan());
  if(connected&&isPlan()&&!localStorage.getItem('autofig.welcome')){
    modal('You’re using your ChatGPT plan');
    body.append(el('p','hint','Eligible drawing requests use your ChatGPT allowance. You can review and manage this app’s usage in ChatGPT settings.'),button('Got it',()=>dialog.close(),'primary'));
    localStorage.setItem('autofig.welcome','1');
  }
  $('brand').textContent=s.name;document.title=s.name+' · Figure studio';
}
const isPlan=()=>['codex','direct'].includes(provider);
async function settings(note=''){
  modal('Inference settings');$('plan-usage').hidden=!(connected&&isPlan());
  const label=el('label','field','Inference backend'),sel=el('select');
  for(const [k,v] of Object.entries(names)){const opt=el('option','',v);opt.value=k;sel.append(opt);}
  sel.value=provider;sel.disabled=busy||replaying||mic.active;label.append(sel);body.append(label);
  sel.onchange=()=>{provider=sel.value;localStorage.setItem('autofig.provider',provider);$('provider-name').textContent=names[provider];settings();};
  if(note)body.append(el('p','hint',note));
  if(isPlan()){
    body.append(el('p','hint','Drawing sends transcript passages and the current figure to OpenAI using your ChatGPT plan allowance. Transcripts and figures stay in this browser’s storage until you clear site data. Sign-in credentials are stored privately on this computer. Disconnect here to remove credentials and revoke access.'));
    const state=el('p','hint');body.append(state);
    try{await sync();}catch(e){state.textContent=e.message;return;}
    if(!dialog.open||!state.isConnected)return;
    state.textContent=connected?'ChatGPT account connected.':'Connect your ChatGPT account to enable live drawing.';
    const manage=el('a','hint','Manage ChatGPT usage');manage.href='https://chatgpt.com/settings/usage';manage.target='_blank';manage.rel='noopener';
    if(connected){
      body.append(button('Disconnect ChatGPT',async()=>{try{const reply=await(await api('disconnect',{})).json();await settings(reply.revoked?'Disconnected.':'Local credentials removed. Check connected apps in ChatGPT settings to revoke access.');}catch(e){state.textContent=e.message;}}));
    }else{
      body.append(button('Continue with ChatGPT',async()=>{
        const win=window.open('about:blank','_blank');if(win)win.opener=null;
        try{const {url}=await(await api('login',{})).json();if(win)win.location=url;else{const a=el('a','hint','Continue in your browser');a.href=url;a.target='_blank';a.rel='noopener';body.append(a);}
          state.textContent='Complete sign-in in the browser, then return here.';}
        catch(e){win?.close();state.textContent=e.message;}
      },'siwc'));body.lastElementChild.setAttribute('data-oai-siwc-button','');
    }body.append(el('br'),manage);
  }else{
    const guidance={ollama:'Uses the model served by Ollama on this computer. Set AUTOFIG_OLLAMA_MODEL to choose the model.',
      'user-key':'Uses the user-owned key in AUTOFIG_USER_API_KEY on the local server. Usage is billed to its API account.',
      managed:'Uses AUTOFIG_MANAGED_API_KEY from the server environment. Usage is billed to the application account.'};
    body.append(el('p','hint',guidance[provider]));
  }
}
window.addEventListener('focus',()=>{if(dialog.open&&$('dialog-title').textContent==='Inference settings'&&isPlan())sync().then(()=>{if(connected&&$('dialog-title').textContent==='Inference settings')settings();}).catch(()=>{});});
$('settings').onclick=$('provider-button').onclick=()=>settings();$('provider-name').textContent=names[provider];
async function authorized(){if(!isPlan()||connected)return true;try{await sync();if(connected)return true;await settings('Sign in before starting this update.');}catch(e){status(e.message);}return false;}
$('mic').onclick=async()=>{
  if(mic.active){mic.stop();return;}
  if(replaying||!await authorized())return;
  if(!localStorage.getItem('autofig.mic-consent')){modal('Microphone transcription');body.append(el('p','hint','Your browser’s speech recognition service may process microphone audio online. Final passages go to your selected drawing provider and are saved in this browser.'),button('Start microphone',()=>{localStorage.setItem('autofig.mic-consent','1');dialog.close();try{mic.start();}catch(e){status(e.message);}},'primary'));return;}
  try{mic.start();}catch(e){status(e.message);}
};
$('form').onsubmit=async e=>{e.preventDefault();const text=$('input').value.trim(),start=performance.now();
  if(!text||replaying||!await authorized())return;
  $('input').value='';enqueue(text,{start});
};
$('input').onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();$('form').requestSubmit();}};
function recordPassage(text,meta){
  const baseIndex=run.activeItem;
  const baseScene=baseIndex!=null&&!replaying?[...scene.values()]:null;
  if(!replaying){delete run.replay;
    if(run.activeItem!=null){delete run.activeItem;markItem(null);}
    $('replay').disabled=false;}
  if(run.fixture){const r={...structuredClone(run),id:crypto.randomUUID(),fixture:false,created:Date.now()};archive.runs.unshift(r);openRun(r);}
  if(run.title==='Untitled session'){run.title=text.split(/\s+/).slice(0,6).join(' ');title();}
  if(!run.entries.length)$('entries').replaceChildren();
  const at=meta.at??Math.max(run.entries.at(-1)?.at??0,Date.now()-run.created);
  const e={text,at,commands:[],provider};if(baseScene){e.baseScene=baseScene;e.baseIndex=baseIndex;scene=new Map(baseScene.map(p=>[p.id,p]));}
  run.entries.push(e);
  const sub=showEntry(e,run.entries.length-1);e.state='queued';sub.textContent='Queued';$('entries').scrollTop=$('entries').scrollHeight;save();
  return {e,sub,meta};
}
function enqueue(text,meta){pending.push(recordPassage(text,meta));drain();}
async function drain(){
  if(busy||replaying)return;
  while(pending.length&&!busy)await processPassage(pending.shift());
}
async function turn(text,meta){return processPassage(recordPassage(text,meta));}
async function processPassage({e,sub,meta,itemScene,message}){
  const target=itemScene??scene;
  busy=true;e.state='running';sub.textContent=message??'';
  const text=e.text;
  const index=run.entries.indexOf(e);
  const recent=[];
  if(!itemScene){
    let remaining=48000;
    for(let i=e.baseScene?e.baseIndex:index-1;i>=0&&remaining>0;i--){
      const passage=run.entries[i].text;
      recent.unshift(passage.slice(-remaining));remaining-=passage.length;
      if(i===e.baseIndex)break;
      if(run.entries[i].baseScene){recent.unshift(run.entries[run.entries[i].baseIndex]?.text??'');break;}
    }
  }
  const m={transcription:meta.transcription??null,endpointLatency:meta.endpointLatency??null};e.metrics=m;if(!itemScene)run.metrics=m;metrics(m);status('Generating drawing…');
  const started=performance.now();let painted=null,done=false,reader;
  try{
    const res=await api('turn',{provider,session:run.id,text,recent,scene:[...target.values()],isolated:!!itemScene});
    reader=res.body.pipeThrough(new TextDecoderStream()).getReader();
    let buffer='';
    while(true){
      const part=await reader.read();if(part.done)break;buffer+=part.value;let end;
      while((end=buffer.indexOf('\n'))!==-1){
        const event=JSON.parse(buffer.slice(0,end));buffer=buffer.slice(end+1);
        if(event.type==='modelText'){m.output=performance.now()-started;metrics(m);continue;}
        if(event.type==='error')throw Error(event.message);
        if(event.type==='done'){done=true;m.rate=event.charsPerSecond;continue;}
        if(event.type!=='command')continue;
        const c=event.command;
        checkPanelLayout(c,event.svg);
        if(c.op!=='noop'&&m.first==null)m.first=performance.now()-started;
        const next=new Map(target),changed=apply(next,c);
        if(changed){
          if(c.op==='panel'||$('paper').classList.contains('plate-mode')){
            await plate.update(next,run.title,c,event.svg);plateMode(next.size>0,next.size);
            if(!next.size)render.restore(next);
          }else render.draw(next.get(c.id),c);
          target.clear();for(const [id,object] of next)target.set(id,object);
          if(event.renderMs!=null)m.render=event.renderMs;
          $('count').textContent=target.size;if(itemScene)sub.textContent='Receiving figure…';
          if(!painted)painted=new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>{
            const now=performance.now();m.visible=now-started;m.e2e=now-meta.start;metrics(m);resolve();})));
        }e.commands.push(c);metrics(m);scheduleSave();
      }
    }
    if(!done)throw Error('The inference stream disconnected.');
    if(painted)await painted;
    e.state='complete';status(painted?'Figure updated':'No drawing change needed');return true;
  }catch(err){
    if(painted)await painted;
    const kept=!!painted&&target.size>0;
    e.state=kept?'partial':'failed';e.error=err.message;
    sub.textContent=kept?'Partial figure · '+e.error:e.error;
    status(kept?'Figure kept · Response incomplete':'Update failed');
    if(isPlan()&&/usage limit|HTTP 429/i.test(e.error)){modal('ChatGPT usage limit reached');body.append(el('p','hint',e.error));const link=el('a','primary','Manage usage');link.href='https://chatgpt.com/settings/usage';link.target='_blank';link.rel='noopener';body.append(link);}
    return false;}
  finally{if(reader)void reader.cancel().catch(()=>{});save();metrics(m);busy=false;}
}
sync().catch(e=>status(e.message));
