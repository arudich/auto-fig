import {Plate} from './plates.js';
import {apply} from './scene.js';
import {repository} from './store.js';
import {microphone} from './transcription.js';
import {icon} from './icons.js';

const $=id=>document.getElementById(id);
const make=(tag,text='',cls='')=>{
  const n=document.createElement(tag);n.textContent=text;if(cls)n.className=cls;return n;
};
const option=(value,label)=>new Option(label,value);
const modelNames=await (await fetch('./model-options.json')).json();
const label=model=>Object.hasOwn(modelNames,model)?modelNames[model]:model;
const status=text=>{$('status').textContent=text;};
async function api(path,data){
  const res=await fetch('/api/'+path,data?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}:{});
  if(!res.ok)throw Error((await res.json()).error||res.statusText);
  return res;
}
const db=await new Promise((resolve,reject)=>{
  const request=indexedDB.open('autofig-comparisons',1);
  request.onupgradeneeded=()=>request.result.createObjectStore('conversations',{keyPath:'id'});
  request.onsuccess=()=>resolve(request.result);request.onerror=()=>reject(request.error);
});
function records(){
  return new Promise((resolve,reject)=>{
    const q=db.transaction('conversations').objectStore('conversations').getAll();
    q.onsuccess=()=>resolve(q.result);q.onerror=()=>reject(q.error);
  });
}
function save(w){
  const tx=db.transaction('conversations','readwrite');tx.objectStore('conversations').put(w);
  tx.onabort=()=>status('Could not save locally. Export this conversation before leaving.');
}
const catalog=await (await api('comparison')).json();
const settings=await (await api('status')).json();
$('brand').textContent=settings.name;
$('connect').hidden=settings.connected;
$('connect').onclick=async()=>{
  const popup=window.open('about:blank','_blank');if(popup)popup.opener=null;
  try{const {url}=await (await api('login',{})).json();if(popup)popup.location=url;else location.assign(url);}
  catch(err){popup?.close();status(err.message);}
};
window.addEventListener('focus',async()=>{try{$('connect').hidden=(await (await api('status')).json()).connected;}catch(err){status(err.message);}});
const workspaces=await records(),pending=new Set(),views=new Map();
const sources=[...catalog.prompts,...repository.read().runs.filter(r=>!r.fixture&&r.entries.length).map(r=>({
  id:r.id,title:r.title,passages:r.entries.map(e=>e.text)
}))];
const sourcePicker=$('sources');
sourcePicker.append(option('','Select a starting point…'));
const sourceGroups=new Map();
for(const source of sources){
  if(source.group&&!sourceGroups.has(source.group)){
    const group=document.createElement('optgroup');
    group.label=source.group;
    sourcePicker.append(group);
    sourceGroups.set(source.group,group);
  }
  (sourceGroups.get(source.group)||sourcePicker).append(option(source.id,source.title));
}
let current;
let dictation;
function finishDictation(input){
  const d=dictation;
  if(!d||(input&&d.input!==input))return;
  d.append(d.preview.textContent.trim());
  dictation=null;
  if(d.mic.active)d.mic.stop();
  d.reset();
}
function addMicrophone(input,actions,target){
  const button=make('button','','secondary dictate'),preview=make('div','','speech-preview');
  const feedback=make('div','','hint'),message=make('span'),external=make('button','Use browser microphone','secondary');
  external.type='button';external.hidden=true;
  feedback.setAttribute('role','status');feedback.append(message,external);actions.before(feedback);
  function explain(text,offer=false){message.textContent=text?text+' ':'';external.hidden=!offer;feedback.hidden=!text;}
  explain(localStorage.getItem('autofig.mic-consent')?'':'Dictation uses your browser’s speech service, which may process audio online.');
  button.type='button';
  preview.setAttribute('aria-live','polite');
  actions.before(preview);actions.prepend(button);
  function show(listening){
    const verb=listening?'Stop dictation':'Dictate';
    button.innerHTML=icon(listening?'stop':'mic');
    button.append(document.createTextNode(verb));
    button.setAttribute('aria-label',verb+' · '+target);
    button.setAttribute('aria-pressed',String(listening));
  }
  show(false);
  async function start(useBrowser){
    if(dictation?.input===input&&dictation.mic.active){dictation.mic.stop();return;}
    finishDictation();
    localStorage.setItem('autofig.mic-consent','1');
    explain('');
    const d={input,preview,reset(){show(false);preview.textContent='';},append(text){
      if(!text)return;
      const draft=input.value+(input.value&&!/\s$/.test(input.value)?' ':'')+text;
      input.value=draft.slice(0,input.maxLength);
      input.dispatchEvent(new Event('input',{bubbles:true}));
      if(draft.length>input.maxLength)status('The instruction reached its character limit.');
    }};
    d.mic=microphone({
      onFinal:text=>{if(dictation===d){preview.textContent='';d.append(text);}},
      onInterim:text=>{if(dictation===d)preview.textContent=text;},
      onState:on=>{if(dictation===d)show(on);},
      onError:message=>{if(dictation===d)explain(message,true);},
      onEnd:()=>{if(dictation===d){dictation=null;d.reset();}}
    });
    dictation=d;
    if(!useBrowser){
      try{d.mic.start();}catch(err){dictation=null;d.reset();explain(err.message,true);}
      return;
    }
    let key='',received=0;
    const close=()=>{if(key)api('microphone/close',{key}).catch(()=>{});};
    d.mic={active:true,stop(){this.active=false;close();if(dictation===d)dictation=null;d.reset();explain('');}};
    show(true);explain('Opening the browser microphone…');
    try{
      const session=await (await api('microphone/open',{})).json();key=session.key;
      if(dictation!==d){close();return;}
      explain('Click Start dictation in your browser. If needed, copy this link into Chrome.');
      const link=make('a','Microphone link');link.href=session.url;link.target='_blank';link.rel='noopener noreferrer';message.append(link);
      while(dictation===d){
        const result=await (await api('microphone/read',{key})).json();
        if(dictation!==d)return;
        const added=result.text.slice(received).trim();if(added)d.append(added);
        received=result.text.length;preview.textContent=result.interim;
        if(result.state==='listening')explain('Listening through your browser.');
        if(result.state==='ended'){finishDictation(input);if(result.error)explain(result.error,true);return;}
        await new Promise(resolve=>setTimeout(resolve,300));
      }
    }catch(err){
      if(dictation===d){d.mic.stop();explain('Browser microphone unavailable. '+err.message,true);}
    }
  }
  button.onclick=()=>start(false);
  external.onclick=()=>start(true);
}
addMicrophone($('common'),$('shared').querySelector('.actions'),'Shared instruction');
window.addEventListener('pagehide',()=>finishDictation());
const active=w=>w.branches.filter(b=>b.selected);
function branch(model,provider){
  return {id:crypto.randomUUID(),model,provider,selected:true,turns:[],scene:[],draft:'',preferredTurn:null};
}
function create(source=null){
  const pref=current?active(current).map(b=>[b.model,b.provider]):[['gpt-6-luna','direct']];
  const w={id:crypto.randomUUID(),created:new Date().toISOString(),title:source?.title||'Untitled conversation',
    source:source?structuredClone(source):null,sharedDraft:source?.passages[0]||'',branches:pref.map(([m,p])=>branch(m,p))};
  workspaces.unshift(w);save(w);open(w);return w;
}
function history(){
  $('history').replaceChildren(...workspaces.slice().sort((a,b)=>b.created.localeCompare(a.created)).map(w=>
    option(w.id,w.title+' · '+new Date(w.created).toLocaleTimeString([],{hour:'2-digit',minute:'2-digit'}))));
  $('history').value=current.id;
}
function open(w){
  finishDictation();
  current=w;localStorage.setItem('autofig.currentComparison',w.id);
  history();sourcePicker.value='';$('common').value=w.sharedDraft;
  const passage=$('passage');
  passage.hidden=!(w.source?.passages.length>1);
  passage.replaceChildren(option('','Load a passage…'),...(w.source?.passages||[]).map((text,i)=>option(String(i),(i+1)+'. '+text.slice(0,44))));
  $('sourceRun').hidden=!(w.source?.passages.length>1);
  $('sourceRun').textContent='Run all '+(w.source?.passages.length||0)+' passages';
  views.clear();$('lanes').replaceChildren();active(w).forEach(b=>showLane(w,b));controls();status('');
}
function controls(){
  const blocked=active(current).some(b=>pending.has(b.id));
  $('broadcast').disabled=blocked;$('sourceRun').disabled=blocked;
  $('download').disabled=current.branches.some(b=>pending.has(b.id));$('models').disabled=blocked;
}
const seconds=ms=>(ms/1000).toFixed(1)+' s';
function laneState(t){
  if(t?.state!=='generating')return t?.state??'Ready';
  const stage=t.metrics.firstVisibleMs!=null?'Figure visible':t.metrics.firstCommandMs!=null?'Received command':
    t.metrics.firstTextMs!=null?'Receiving drawing instructions':t.context?.local?'Applying local edit':
    t.context?'Waiting for model output':'Waiting for server';
  return stage+' · '+seconds(Math.max(0,Date.now()-Date.parse(t.created)));
}
setInterval(()=>{
  for(const b of current?.branches||[]){
    const t=b.turns.at(-1),v=views.get(b.id);
    if(v&&t?.state==='generating')v.state.textContent=laneState(t);
  }
},1000);
const viewer=$('figureViewer'),viewerArt=$('viewerArt');
viewerArt.addEventListener('click',event=>{
  if(event.target.closest('svg'))viewer.close();
});
function expandFigure(title,svg){
  const original=svg.parentElement;
  $('viewerTitle').textContent=title;
  viewerArt.replaceChildren(svg);
  viewer.showModal();
  viewerArt.scrollTop=0;
  viewer.addEventListener('close',()=>{
    if(original)original.append(svg);
    viewerArt.replaceChildren();
  },{once:true});
}
function updated(w,b){
  const v=views.get(b.id);
  if(!v)return;
  const latest=b.turns.at(-1);
  v.state.textContent=laneState(latest);v.send.disabled=pending.has(b.id);
  v.review.disabled=pending.has(b.id)||!b.scene.length;
  v.turns.replaceChildren();
  for(const [i,t] of b.turns.entries()){
    const row=make('div','','turn');
    row.append(make('p',t.input),make('small',[t.audience==='shared'?'Shared':label(b.model),t.error||t.state,
      t.metrics.firstTextMs!=null?seconds(t.metrics.firstTextMs)+' to first text':'',
      t.metrics.firstCommandMs!=null?seconds(t.metrics.firstCommandMs)+' to first command':'',
      t.metrics.firstVisibleMs!=null?seconds(t.metrics.firstVisibleMs)+' to figure':'',
      t.metrics.totalMs!=null?seconds(t.metrics.totalMs)+' total':''].filter(Boolean).join(' · ')));
    if(t.state==='complete'&&t.sceneAfter?.length){
      const inspect=make('button','View figure','secondary');
      inspect.onclick=()=>{
        const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
        expandFigure(label(b.model)+' · Turn '+(i+1),svg);
        new Plate(svg).restore(new Map(t.sceneAfter.map(p=>[p.id,p])),w.title).catch(err=>{
          if(viewerArt.contains(svg))viewerArt.textContent=err.message;
        });
      };
      const chosen=b.preferredTurn===t.id;
      const pick=make('button',chosen?'✓ Preferred for this model':'Prefer for this model','secondary');
      pick.setAttribute('aria-pressed',String(chosen));
      pick.type='button';pick.onclick=()=>{b.preferredTurn=b.preferredTurn===t.id?null:t.id;save(w);updated(w,b);};
      row.append(document.createTextNode(' '),inspect,document.createTextNode(' '),pick);
    }
    v.turns.append(row);
  }
  v.turns.scrollTop=v.turns.scrollHeight;
}
function showLane(w,b){
  const card=make('article','','lane'),head=make('div','','lane-head'),state=make('span','','state');
  head.append(make('h2',label(b.model)),state);card.append(head,make('div',b.model+' · '+b.provider,'meta'));
  const art=make('div','','art'),svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
  const expand=make('button','Expand figure','secondary expand');
  expand.setAttribute('aria-label','Expand '+label(b.model)+' figure');
  expand.onclick=()=>expandFigure(label(b.model)+' · Current figure',svg);
  art.onclick=()=>{if(svg.childElementCount)expand.click();};
  svg.setAttribute('aria-label',label(b.model)+' figure');art.append(svg);card.append(expand,art);
  const turns=make('div','','turns');card.append(turns);
  const form=make('form'),caption=make('label','Instruction for '+label(b.model)),input=make('textarea','','reply');
  input.rows=2;input.maxLength=12000;input.value=b.draft;caption.append(input);form.append(caption);
  const actions=make('div','','actions'),send=make('button','Send to '+label(b.model),'primary');
  const review=make('button','Review rendered figure','secondary');review.type='button';
  review.title='Send the current picture and your instruction to this model for one visual revision';
  review.onclick=()=>{
    if(pending.has(b.id)||!b.scene.length)return;
    finishDictation(input);
    const text=input.value.trim()||'Inspect the attached rendering as a first-time reader. Revise the figure where its visual explanation or layout falls short. Preserve accurate geometry and facts.';
    b.draft='';input.value='';deliver(w,b,[text],'private',crypto.randomUUID(),true);
  };
  actions.append(review,send);form.append(actions);addMicrophone(input,actions,label(b.model));card.append(form);
  const details=make('details'),note=make('textarea','','note');
  note.setAttribute('aria-label','Review notes for '+label(b.model));note.value=b.note||'';
  details.append(make('summary','Review notes'),note);card.append(details);$('lanes').append(card);
  const plate=new Plate(svg);views.set(b.id,{plate,turns,state,send,review});
  if(b.scene.length)plate.restore(new Map(b.scene.map(p=>[p.id,p])),w.title).catch(err=>status(err.message));
  updated(w,b);
  input.oninput=()=>{b.draft=input.value;save(w);};note.oninput=()=>{b.note=note.value;save(w);};
  form.onsubmit=e=>{e.preventDefault();if(pending.has(b.id))return;finishDictation(input);const text=input.value.trim();if(!text)return;
    b.draft='';input.value='';deliver(w,b,[text],'private',crypto.randomUUID());};
}
async function deliver(w,b,passages,audience,batch,visualReview=false){
  if(pending.has(b.id))return;
  pending.add(b.id);controls();
  try{
    for(const text of passages){
      const scene=new Map(b.scene.map(p=>[p.id,p])),recent=[];
      let remaining=48000;
      for(let i=b.turns.length-1;i>=0&&remaining>0;i--){
        const input=b.turns[i].input;recent.unshift(input.slice(-remaining));remaining-=input.length;
      }
      if(w.title==='Untitled conversation'){w.title=text.split(/\s+/).slice(0,8).join(' ');if(current===w)history();}
      const t={id:crypto.randomUUID(),batch,audience,input:text,created:new Date().toISOString(),
        state:'generating',commands:[],metrics:{},sceneBefore:[...scene.values()]};
      b.turns.push(t);save(w);updated(w,b);
      const start=performance.now(),elapsed=()=>Math.round(performance.now()-start);
      try{
        let preview;
        if(visualReview){
          const plate=new Plate(document.createElementNS('http://www.w3.org/2000/svg','svg'));
          await plate.restore(scene,w.title);
          let width=1200,png=await plate.png(width,2000);
          while(png.size>950000){
            width=Math.floor(width*.75);png=await plate.png(width,2000);
          }
          preview=await new Promise((resolve,reject)=>{
            const reader=new FileReader();
            reader.onload=()=>resolve(reader.result.split(',')[1]);reader.onerror=()=>reject(reader.error);
            reader.readAsDataURL(png);
          });
          t.visualReview=true;
        }
        const res=await api('turn',{session:b.id,provider:b.provider,model:b.model,text,
          recent,scene:t.sceneBefore,capture:true,preview});
        const reader=res.body.pipeThrough(new TextDecoderStream()).getReader();let tail='',done=false;
        while(true){
          const part=await reader.read();if(part.done)break;
          const lines=(tail+part.value).split('\n');tail=lines.pop();
          for(const line of lines){
            if(!line.trim())continue;
            const e=JSON.parse(line);
            if(e.type==='context'){t.context=e;continue;}
            if(e.type==='modelText'){t.metrics.firstTextMs=elapsed();continue;}
            if(e.type==='record'){t.output=e.output;t.usage=e.usage;continue;}
            if(e.type==='error')throw Error(e.message);
            if(e.type==='done'){done=true;t.metrics.charsPerSecond=e.charsPerSecond;continue;}
            if(e.type!=='command')continue;
            t.metrics.firstCommandMs??=elapsed();t.commands.push({atMs:elapsed(),command:e.command,renderMs:e.renderMs});
            if(apply(scene,e.command)){
              b.scene=[...scene.values()];save(w);
              const v=views.get(b.id);
              if(v){await v.plate.update(scene,w.title,e.command,e.svg);
                if(!document.hidden&&views.get(b.id)===v&&t.metrics.firstVisibleMs==null){
                  requestAnimationFrame(()=>requestAnimationFrame(()=>{
                    if(!document.hidden&&views.get(b.id)===v){t.metrics.firstVisibleMs??=elapsed();save(w);updated(w,b);}
                  }));
                }
              }
            }
          }
        }
        if(!done)throw Error('Stream ended before completion.');
        t.state='complete';
      }catch(err){t.state='failed';t.error=err.message;}
      finally{t.sceneAfter=[...scene.values()];t.metrics.totalMs=elapsed();save(w);updated(w,b);}
      if(t.state==='failed')break;
    }
  }finally{pending.delete(b.id);updated(w,b);controls();}
}
function startShared(passages){
  const w=current;if(active(w).some(b=>pending.has(b.id)))return;
  if(w.title==='Untitled conversation'){w.title=passages[0].split(/\s+/).slice(0,8).join(' ');history();}
  const batch=crypto.randomUUID();for(const b of active(w))deliver(w,b,passages,'shared',batch);
}
$('shared').onsubmit=e=>{e.preventDefault();if(active(current).some(b=>pending.has(b.id)))return;finishDictation($('common'));const text=$('common').value.trim();if(!text)return;
  current.sharedDraft='';$('common').value='';save(current);startShared([text]);};
$('common').oninput=()=>{current.sharedDraft=$('common').value;save(current);};
$('passage').onchange=()=>{
  if($('passage').value==='')return;
  current.sharedDraft=current.source.passages[Number($('passage').value)];$('common').value=current.sharedDraft;
  $('passage').value='';save(current);
};
$('sourceRun').onclick=()=>startShared(current.source.passages);
$('history').onchange=()=>open(workspaces.find(w=>w.id===$('history').value));
sourcePicker.onchange=()=>{const source=sources.find(s=>s.id===sourcePicker.value);if(source)create(source);};
$('new').onclick=()=>{create();$('common').focus();};

function modelChoices(){
  const provider=$('provider').value;
  const selected=current.branches.filter(b=>b.provider===provider);
  const candidates=new Set([...(provider==='ollama'?[catalog.localModel]:[...Object.keys(modelNames),...catalog.models]),...selected.map(b=>b.model)]);
  $('choices').replaceChildren();for(const model of candidates){
    const row=make('label'),box=make('input');box.type='checkbox';box.value=model;
    box.checked=selected.some(b=>b.model===model&&b.selected);row.append(box,document.createTextNode(' '+label(model)));$('choices').append(row);
  }
}
$('models').onclick=()=>{$('provider').value=active(current)[0].provider;$('custom').value='';modelChoices();$('picker').showModal();};
$('provider').onchange=modelChoices;$('cancel').onclick=()=>$('picker').close();
$('selection').onsubmit=e=>{e.preventDefault();const provider=$('provider').value;
  const models=new Set([...$('choices').querySelectorAll(':checked')].map(box=>box.value));
  const custom=$('custom').value.trim();if(custom)models.add(custom);
  if(!models.size||[...models].some(m=>!/^[-\w./:]{1,120}$/.test(m))){$('custom').setCustomValidity('Select at least one valid model ID.');$('custom').reportValidity();$('custom').setCustomValidity('');return;}
  for(const b of current.branches)b.selected=b.provider===provider&&models.has(b.model);
  for(const model of models)if(!current.branches.some(b=>b.provider===provider&&b.model===model))current.branches.push(branch(model,provider));
  save(current);$('picker').close();open(current);
};
$('download').onclick=async()=>{
  const w=current;
  try{
    const data=structuredClone(w);
    for(const b of data.branches){
      const scenes=[['finalSvg',b.scene]];
      const preferred=b.turns.find(t=>t.id===b.preferredTurn);
      if(preferred?.sceneAfter)scenes.push(['preferredSvg',preferred.sceneAfter]);
      for(const [key,scene] of scenes)if(scene.length){
        const plate=new Plate(document.createElementNS('http://www.w3.org/2000/svg','svg'));
        await plate.restore(new Map(scene.map(p=>[p.id,p])),w.title);b[key]=await plate.exportSvg().text();
      }
    }
    const url=URL.createObjectURL(new Blob([JSON.stringify({schema:'autofig.comparison.v1',exportedAt:new Date().toISOString(),conversation:data},null,2)],{type:'application/json'}));
    const a=make('a');a.href=url;a.download=(w.title.replace(/[^\w-]+/g,'-')||'comparison')+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  }catch(err){status(err.message);}
};
for(const w of workspaces){
  let changed=false;
  for(const b of w.branches)for(const t of b.turns)if(t.state==='generating'){
    t.state='interrupted';t.sceneAfter??=b.scene;changed=true;
  }
  if(changed)save(w);
}
if(workspaces.length)open(workspaces.find(w=>w.id===localStorage.getItem('autofig.currentComparison'))||workspaces[0]);
else create();
