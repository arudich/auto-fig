import {checkPanelLayout} from './label-check.js';
import {saveExport} from './project-exports.js';
import {Plate} from './plates.js';
import {apply} from './scene.js';
import {repository} from './store.js';
import {dictationControls} from './dictation.js';
import {snapshotPng} from './review-image.js';

const $=id=>document.getElementById(id);
const make=(tag,text='',cls='')=>{
  const n=document.createElement(tag);n.textContent=text;if(cls)n.className=cls;return n;
};
function choice(value,text,action,selected=false){
  const b=make('button',text,'secondary');b.type='button';b.value=value;b.onclick=action;
  b.setAttribute('aria-pressed',String(selected));return b;
}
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
function showSources(){
  const query=$('sourceFilter').value.trim().toLowerCase();
  const matches=sources.filter(s=>(s.title+' '+(s.group||'')).toLowerCase().includes(query));
  sourcePicker.replaceChildren(...matches.map(s=>choice(s.id,s.title,()=>create(s))));
  if(!matches.length)sourcePicker.textContent='No matching prompts.';
}
$('sourceFilter').oninput=showSources;showSources();
let current;
const {addMicrophone,finishDictation}=dictationControls(make,api,status);
addMicrophone($('common'),$('shared').querySelector('.actions'),'Shared instruction');
window.addEventListener('pagehide',()=>finishDictation());
const active=w=>w.branches.filter(b=>b.selected);
function branch(model,provider){
  return {id:crypto.randomUUID(),model,provider,selected:true,turns:[],scene:[],draft:'',preferredTurn:null};
}
function create(source=null){
  const pref=current?active(current).map(b=>[b.model,b.provider]):[[settings.defaultModel||'gpt-6.2-sol','direct']];
  const w={id:crypto.randomUUID(),created:new Date().toISOString(),title:source?.title||'Untitled conversation',
    source:source?structuredClone(source):null,sharedDraft:source?.passages[0]||'',branches:pref.map(([m,p])=>branch(m,p))};
  workspaces.unshift(w);save(w);open(w);return w;
}
function history(){
  $('history').replaceChildren(...workspaces.slice().sort((a,b)=>b.created.localeCompare(a.created)).map(w=>
    choice(w.id,w.title+' · '+new Date(w.created).toLocaleTimeString([],{hour:'2-digit',minute:'2-digit'}),()=>open(w),w.id===current.id)));
}
function open(w){
  finishDictation();
  current=w;localStorage.setItem('autofig.currentComparison',w.id);
  history();$('common').value=w.sharedDraft;
  const passage=$('passage');
  passage.hidden=!(w.source?.passages.length>1);
  passage.replaceChildren(...(w.source?.passages||[]).map((text,i)=>choice(String(i),(i+1)+'. '+text.slice(0,44),()=>{
    w.sharedDraft=text;$('common').value=text;save(w);
  })));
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
  if(t?.state==='partial')return 'Figure kept · Response incomplete';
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
    if((t.state==='complete'||t.state==='partial')&&t.sceneAfter?.length){
      const inspect=make('button','View figure','secondary');
      inspect.onclick=()=>{
        const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
        expandFigure(label(b.model)+' · Turn '+(i+1),svg);
        new Plate(svg).restore(new Map(t.sceneAfter.map(p=>[p.id,p])),w.title).catch(err=>{
          if(viewerArt.contains(svg))viewerArt.textContent=err.message;
        });
      };
      const room=make('button','Review this revision','secondary');
      room.onclick=async()=>{
        room.disabled=true;
        try{
          const plate=new Plate(document.createElementNS('http://www.w3.org/2000/svg','svg'));
          await plate.restore(new Map(t.sceneAfter.map(p=>[p.id,p])),w.title);
          const id=t.id;
          await api('reviews/create',{room:id,title:w.title,prompt:b.turns.slice(0,i+1).map(turn=>turn.input).join('\n\n').slice(-48000),
            originalObjective:b.turns[0].input,model:b.model,scene:t.sceneAfter,png:await snapshotPng(plate)});
          location.assign('review.html?room='+id);
        }catch(err){status(err.message);room.disabled=false;}
      };

      const chosen=b.preferredTurn===t.id;
      const pick=make('button',chosen?'✓ Preferred for this model':'Prefer for this model','secondary');
      pick.setAttribute('aria-pressed',String(chosen));
      pick.type='button';pick.onclick=()=>{b.preferredTurn=b.preferredTurn===t.id?null:t.id;save(w);updated(w,b);};
      row.append(document.createTextNode(' '),inspect,document.createTextNode(' '),pick,document.createTextNode(' '),room);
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
      let reader,changed=false;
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
          originalObjective:b.turns.length>1?b.turns[0].input:undefined,recent,scene:t.sceneBefore,capture:true,preview});
        reader=res.body.pipeThrough(new TextDecoderStream()).getReader();let tail='',done=false;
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
            checkPanelLayout(e.command,e.svg);
            t.metrics.firstCommandMs??=elapsed();
            const next=new Map(scene);
            if(apply(next,e.command)){
              const v=views.get(b.id);
              if(v){await v.plate.update(next,w.title,e.command,e.svg);
                if(!document.hidden&&views.get(b.id)===v&&t.metrics.firstVisibleMs==null){
                  requestAnimationFrame(()=>requestAnimationFrame(()=>{
                    if(!document.hidden&&views.get(b.id)===v){t.metrics.firstVisibleMs??=elapsed();save(w);updated(w,b);}
                  }));
                }
              }
              scene.clear();for(const [id,object] of next)scene.set(id,object);
              changed=true;b.scene=[...scene.values()];save(w);
            }
            t.commands.push({atMs:elapsed(),command:e.command,renderMs:e.renderMs});
          }
        }
        if(!done)throw Error('Stream ended before completion.');
        t.state='complete';
      }catch(err){t.state=changed&&scene.size?'partial':'failed';t.error=err.message;}
      finally{
        if(reader)void reader.cancel().catch(()=>{});
        t.sceneAfter=[...scene.values()];t.metrics.totalMs=elapsed();save(w);updated(w,b);
      }
      if(t.state==='failed'||t.state==='partial')break;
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
$('sourceRun').onclick=()=>startShared(current.source.passages);
$('new').onclick=()=>{create();$('common').focus();};

let provider='direct';
function modelChoices(){
  const backends={direct:'ChatGPT · Direct Responses',codex:'Codex App Server',ollama:'Ollama','user-key':'User API key',managed:'Application-managed API'};
  $('provider').replaceChildren(...Object.entries(backends).map(([id,name])=>choice(id,name,()=>{provider=id;modelChoices();},id===provider)));
  const selected=current.branches.filter(b=>b.provider===provider);
  const candidates=new Set([...(provider==='ollama'?[catalog.localModel]:[...Object.keys(modelNames),...catalog.models]),...selected.map(b=>b.model)]);
  $('choices').replaceChildren();for(const model of candidates){
    const row=make('label'),box=make('input');box.type='checkbox';box.value=model;
    box.checked=selected.some(b=>b.model===model&&b.selected);row.append(box,document.createTextNode(' '+label(model)));$('choices').append(row);
  }
}
$('models').onclick=()=>{provider=active(current)[0].provider;$('custom').value='';modelChoices();$('picker').showModal();};
$('cancel').onclick=()=>$('picker').close();
$('selection').onsubmit=e=>{e.preventDefault();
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
    status(await saveExport({kind:'comparison',title:w.title,payload:{
      schema:'autofig.comparison.v1',exportedAt:new Date().toISOString(),conversation:data
    }}));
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
