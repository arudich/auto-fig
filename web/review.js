import {checkPanelLayout} from './label-check.js';
import {revisionContext} from './review-context.js';
import {saveExport} from './project-exports.js';
import {Plate} from './plates.js';
import {apply} from './scene.js';
import {dictationControls} from './dictation.js';
import {snapshotPng,previewPng} from './review-image.js';
import {setupLibrary} from './review-library.js';

const $=id=>document.getElementById(id);
const make=(tag,text='',cls='')=>{
  const el=document.createElement(tag);el.textContent=text;if(cls)el.className=cls;return el;
};
const status=text=>{$('status').textContent=text;};
async function api(path,data,signal=AbortSignal.timeout(15000)){
  const options=data?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}:{};
  const res=await fetch('/api/'+path,{...options,signal});
  if(!res.ok){const body=await res.json().catch(()=>({}));throw Error(body.error||res.statusText);}
  return res;
}
const params=new URLSearchParams(location.search),room=params.get('room')||'graph-diffusion';
const endpoint='reviews?room='+encodeURIComponent(room);
// The first draw, what the machine check flagged, the redraw and which was kept, for every figure of this room.
const historyUrl=id=>'ablation.html?room='+encodeURIComponent(room)+(id?'#'+encodeURIComponent(id):'');
const {finishDictation,addMicrophone}=dictationControls(make,api,status);
let data,selected,busy=false,drawing=null;
// The drawer is chosen in the header. The visual reviewer stays on Sol until its Claude path exists.
let model='gpt-6.2-sol',provider='direct';
const reviewer='gpt-6.2-sol';
const firstDraft='autofig.review.new-draft';
const firstFailureKey=firstDraft+'.failure';
const layoutGuidance='Preserve the original objective and evidence. Give labels more room in their own blocks, use short section headings, and reserve a gutter between adjacent labels.';
let firstFailure=null;
const DRAW_IDLE_MS=60000,DRAW_LIMIT_MS=180000;
const names={'gpt-6-luna':'Luna','gpt-6.1-terra':'Terra','gpt-6.2-sol':'Sol','claude-opus-5-5':'Claude Opus 5.5'};
const pick=(box,text,on,handler)=>{
  const b=make('button',text,'grade-option');b.type='button';b.setAttribute('aria-pressed',String(on));
  b.disabled=busy;b.onclick=handler;box.append(b);return b;
};
const imageUrl=id=>'/api/'+endpoint+'&image='+encodeURIComponent(id);
const roomUrl=id=>'review.html?room='+encodeURIComponent(id);
const number=id=>data.revisions.findIndex(r=>r.id===id)+1;
const suggestionIds=()=>JSON.parse(localStorage.getItem(draftKey()+'.suggestions')||'[]');
const draftKey=(revision=selected.id)=>JSON.stringify(['autofig.review.draft',room,revision]);
function clearDraft(key=draftKey()){
  localStorage.removeItem(key);localStorage.removeItem(key+'.suggestions');
}
function showFirstRetry(){
  const retry=$('retryFirst');
  retry.hidden=!firstFailure||firstFailure.prompt!==$('newPrompt').value.trim();
  retry.textContent=!firstFailure?.message||firstFailure.message.includes('Label layout:')?'Retry with layout guidance':
    firstFailure.layoutContext?'Retry with diagnostic':'Retry drawing';
  retry.disabled=busy||!!drawing;
}
function saveFirstFailure(record){
  firstFailure=record;
  try{
    if(record)localStorage.setItem(firstFailureKey,JSON.stringify(record));
    else localStorage.removeItem(firstFailureKey);
  }catch{
    if(record){
      try{localStorage.setItem(firstFailureKey,JSON.stringify({...record,layoutContext:''}));}catch{}
    }
  }
  showFirstRetry();
}
function layoutContextFor(rejected){
  let context='The local renderer rejected these commands. Address each diagnostic and return valid replacements. Keep the original objective, evidence, and already accepted panels.\n';
  for(const {message,command} of [...rejected.values()].slice(0,4)){
    const detail=(command.id||'unidentified')+' ('+(command.kind||command.op||'command')+'): '+message.slice(0,300)+'\n';
    const source=JSON.stringify(command);
    context+=detail;
    if(context.length+source.length<10000)context+='Rejected panel source: '+source+'\n';
  }
  return context;
}
function addEntry(title,body){
  const div=make('div','','entry');div.append(make('strong',title),document.createTextNode(body));$('logbook').append(div);
}
function select(id){
  finishDictation();
  selected=data.revisions.find(r=>r.id===id)||data.revisions.at(-1);
  const url=new URL(location.href);url.searchParams.set('room',room);url.searchParams.set('v',selected.id);history.replaceState(null,'',url);
  $('words').value=localStorage.getItem(draftKey())||'';
  $('figure').src=imageUrl(selected.id);
  showDrawing();
  $('comparison').hidden=true;$('paperView').hidden=false;
  render();
}
function showDrawing(){
  const live=!drawing?.first&&drawing?.parent===selected.id&&drawing.changed;
  $('live').hidden=!live;
  $('figure').hidden=!!live;
  $('firstLive').hidden=!drawing?.first||!drawing.changed;
}
function lineageFor(revision=selected){
  const path=[];let r=revision;
  while(r){path.unshift(r);r=data.revisions.find(p=>p.id===r.parent);}
  return path;
}
function render(){
  $('title').textContent=data.title;
  $('version').textContent='Revision '+number(selected.id)+' · '+(names[selected.model]||selected.model);
  if(!selected.parent&&data.dataCase?.draftNote)$('version').textContent+=' · '+data.dataCase.draftNote;
  const extent=data.editExtents?.[selected.id];
  if(extent)$('version').textContent+=' · '+({captions:'Captions changed; drawing identical',appearance:'Presentation changed',labels:'Labels inside the drawing changed',body:'Figure body changed','same artwork':'Identical vector artwork',unchanged:'Identical scene'}[extent]);
  $('compare').hidden=!selected.parent;$('compare').disabled=busy;
  $('compare').textContent=$('comparison').hidden?'Compare with parent':'Show selected revision';
  const pairVote=$('pairVote');pairVote.hidden=$('comparison').hidden;pairVote.replaceChildren();
  const excluded=data.feedback.filter(f=>f.revision===selected.id&&f.kind==='scope').at(-1)?.value==='different-question';
  if(!pairVote.hidden){
    pairVote.append(make('strong',data.originalObjective||data.prompt));
    pairVote.append(make('span',excluded?'Comparison excluded. The question changed.':(data.comparisonQuestions?.[selected.id] || 'Which drawing explains this better?')));
    const vote=data.feedback.filter(f=>f.revision===selected.id&&f.kind==='preference').at(-1)?.value;
    if(!excluded)for(const [value,caption] of [['parent','Revision '+number(selected.parent)],['current','Revision '+number(selected.id)],['tie','Equally clear'],['neither','Neither explains it']]){
      pick(pairVote,caption,vote===value,()=>recordGrade('preference',vote===value?'clear':value));
    }
    pick(pairVote,excluded?'Reopen comparison':'Different question',excluded,()=>recordGrade('scope',excluded?'clear':'different-question'));
  }
  $('versions').replaceChildren();for(const r of data.revisions){
    const b=pick($('versions'),String(number(r.id)),r===selected,()=>select(r.id));
    b.setAttribute('aria-label','View revision '+number(r.id));b.title=r.parent?'From revision '+number(r.parent):'Starting figure';
  }
  $('drawHistory').href=historyUrl(selected.id);
  const records=(data.machineEvents||[]).map(f=>({...JSON.parse(f.value),eventId:f.id,kind:f.kind,revision:f.revision}));
  const suggestion=records.filter(e=>e.kind==='machine-design-end'&&e.revision===selected.id).at(-1);
  const designBox=$('designReview');designBox.replaceChildren();
  if(suggestion?.review){
    const r=suggestion.review;
    designBox.append(make('strong',r.decision==='finish'?'Reviewer would keep this figure':(names[suggestion.model]||suggestion.model)+'’s suggested edit'),
      make('p',r.observation));
    const findings=Object.values(r.findings||{});
    if(findings.length){
      const list=make('ul');
      findings.forEach(finding=>list.append(make('li',finding)));
      designBox.append(list);
    }
    if(r.decision==='revise'){
      designBox.append(make('p',r.instruction));
      const use=make('button','Add suggestion to draft','secondary');use.type='button';use.disabled=busy;
      use.onclick=()=>{
        const field=$('words'),instruction=r.instruction+'\nPreserve: '+r.preserve;
        if(!field.value.includes(instruction)){
          const draft=[field.value.trim(),instruction].filter(Boolean).join('\n\n');
          if(draft.length>field.maxLength){status('Shorten your draft before adding the suggestion.');return;}
          field.value=draft;field.dispatchEvent(new Event('input'));
          localStorage.setItem(draftKey()+'.suggestions',JSON.stringify([...new Set([...suggestionIds(),suggestion.eventId])]));
        }
        field.focus();
      };
      designBox.append(use);
    }
  }else if(suggestion?.error){designBox.append(make('p','Visual review failed · '+suggestion.error));}
  const request=data.feedback.filter(f=>f.revision===selected.id&&f.kind==='request').at(-1);
  const attempt=request&&(records.find(f=>f.request===request.id&&f.kind==='machine-draw-end')||
    records.find(f=>f.request===request.id&&f.kind==='machine-stream-error'));
  const partial=records.find(f=>f.request===selected.id&&f.kind==='machine-draw-end'&&f.state==='partial');
  const saved=request&&data.revisions.some(r=>r.id===request.id);
  const start=request&&records.find(f=>f.request===request.id&&f.kind==='machine-draw-start');
  const notice=$('attempt');
  const active=drawing?.parent===selected.id;
  notice.hidden=!active&&!partial&&(!request||saved);
  if(!notice.hidden){
    if(active)notice.textContent=drawing.message;
    else if(request&&!saved)notice.textContent=attempt?(names[start?.model]||start?.model||'Drawer')+' · '+attempt.detail:
      'Request recorded. No saved figure or final outcome for this attempt.';
    else notice.textContent=partial.detail;
  }
  const retry=$('restoreRequest');
  retry.hidden=active||!request||saved;
  if(!retry.hidden)retry.onclick=()=>{
    $('words').value=request.value;
    $('words').dispatchEvent(new Event('input'));
    $('words').focus();
    status('Saved request loaded. Draw when ready.');
  };
  const repair=$('repairPartial');
  repair.hidden=!partial?.layoutContext;
  repair.disabled=busy||!!drawing;
  if(!repair.hidden){
    repair.textContent=partial.detail.includes('Label layout:')?'Repair figure layout':'Repair incomplete figure';
    repair.onclick=()=>drawFigure({repair:partial.layoutContext});
  }
  const audit=records.filter(r=>r.revision===selected.id&&r.kind==='machine-title-end').at(-1);
  const checking=records.some(r=>r.revision===selected.id&&r.kind==='machine-title-start');
  $('titleCheck').hidden=false;
  if(!audit){
    if(checking) $('titleCheck').textContent='Headline review requested. No verdict recorded yet.';
    else {
      const button=make('button','Check headline','secondary');button.disabled=busy;
      button.onclick=async()=>{
        const id=selected.id;button.disabled=true;button.textContent='Checking headline…';
        try{await api('reviews/check-title',{room,id},AbortSignal.timeout(120000));data=await (await api(endpoint)).json();render();}
        catch(error){status('Headline check unavailable: '+error.message);button.disabled=false;button.textContent='Check headline';}
      };
      $('titleCheck').replaceChildren(button);
    }
  }
  if(audit) $('titleCheck').textContent=audit.review?'Headline check · '+audit.review.verdict+' · '+audit.review.reason:
       'Headline check unavailable · '+(audit.error||'No verdict received.');
  if(audit?.review?.verdict==='revise'){
    const button=make('button','Use “'+audit.review.replacement+'”','secondary');
    button.disabled=busy;
    button.onclick=async()=>{
      const parent=selected.id,id=crypto.randomUUID();busy=true;render();
      try{
        await api('reviews/apply-title',{room,parent,id});
        data=await (await api(endpoint)).json();select(id);status('Headline edited. Revision '+number(id)+' saved.');
      }catch(error){status(error.message);}finally{busy=false;render();}
    };
    $('titleCheck').append(document.createElement('br'),button);
  }
  $('logbook').replaceChildren();
  for(const r of lineageFor()){
    if(r.parent||!data.dataCase)addEntry(r.parent?'Revision '+number(r.id)+' · from '+number(r.parent):'Original prompt',r.text);
    const step=data.automatedChain?.stages.find(s=>s.id===r.id);
    if(step?.critique)addEntry(data.automatedChain.critic.toUpperCase()+' critic · '+number(r.id),step.critique.observation+'\n'+step.critique.instruction);
    for(const f of data.feedback.filter(f=>f.revision===r.id&&['request','comment'].includes(f.kind))){
      // Successful requests are already the next revision's transcript entry.
      if(f.kind==='request'&&lineageFor().some(x=>x.id===f.id))continue;
      const terminal=records.find(t=>t.request===f.id&&t.kind==='machine-draw-end')||records.find(t=>t.request===f.id&&t.kind==='machine-stream-error');
      addEntry((f.kind==='comment'?'Comment':'Revision request')+' · '+number(r.id),f.value+(terminal?'\n'+terminal.detail:''));
    }
  }
  $('logbook').scrollTop=$('logbook').scrollHeight;
  const chain=data.automatedChain,box=$('chainReview');box.replaceChildren();
  if(chain){
    const stage=chain.stages.find(s=>s.id===selected.id);
    const assess=(title,kind,options)=>{
      box.append(make('h2',title));
      const value=data.feedback.filter(f=>f.revision===selected.id&&f.kind===kind).at(-1)?.value;
      for(const [id,label] of options)pick(box,label,id===value,()=>recordGrade(kind,id===value?'clear':id));
    };
    if(stage?.critique){
      box.append(make('p',stage.critique.instruction));
      assess('Was the Critic’s Advice Useful?','critic-helpfulness',[['useful','Useful'],['mixed','Partly'],['misguided','Misguided']]);
    }
    if(selected.id===chain.stages.at(-1).id){
      assess('How Did This Chain Compare With Its Draft?','chain-outcome',[['better','Better'],['similar','About the same'],['worse','Worse']]);
    }
  }
  $('rubric').replaceChildren();$('verdict').replaceChildren();
  for(const [kind,label] of [['orientation','Orientation'],['mechanism','Mechanism'],['evidence','Visual evidence'],['legibility','Legibility'],['decision','Slide decision'],['preference','Compared to parent']]){
    if(kind==='preference'&&(!selected.parent||excluded))continue;
    const row=make('div','','grade-row');row.setAttribute('role','group');row.setAttribute('aria-label',label);
    const description={orientation:'Can you immediately identify the question and quantities?',mechanism:'Can you explain what causes the result?',evidence:'Can you trace the example through the marks?',legibility:'Can you read and connect the labels and marks?'};
    const heading=make('strong',label);heading.title=description[kind]||label;row.append(heading);
    const current=data.feedback.filter(f=>f.revision===selected.id&&f.kind===kind).at(-1)?.value;
    const options=kind==='preference'?[['current','Prefer this'],['parent','Prefer parent'],['tie','Tie'],['neither','Neither explains it']]:kind==='decision'?[['slide-ready','Slide-ready'],['revise','Needs revision']]:[0,1,2,3].map(n=>[String(n),String(n)]);
    for(const [value,caption] of options)pick(row,caption,value===current,()=>recordGrade(kind,value===current?'clear':value));
    $(['decision','preference'].includes(kind)?'verdict':'rubric').append(row);
  }
  $('models').textContent=data.drawingMode==='compact'?'Drawer and reviewer · Sol · Compact drawing':'Drawer and reviewer · Sol';
  for(const id of ['words','note','expand','suggest'])$(id).disabled=busy;
  $('revise').disabled=busy||!!drawing;
  $('exportNext').disabled=busy||!!drawing;
  $('drawFirst').disabled=busy||!!drawing;
  $('drawFirst').textContent=drawing?.first?'Drawing…':'Draw figure';
  showFirstRetry();
  $('newPrompt').readOnly=!!drawing?.first;
  $('stopDraw').hidden=!drawing||drawing.first;
  $('stopFirst').hidden=!drawing?.first;
  $('stopDraw').disabled=$('stopFirst').disabled=!!drawing?.saving||!!drawing?.controller.signal.aborted;
  for(const b of $('micActions').querySelectorAll('button'))b.disabled=busy;
}
async function feedback(id,kind,value,signal){
  const event={id,revision:selected.id,room,kind,value,...(kind==='request'?{model}:{})};
  if(['request','comment'].includes(kind)&&suggestionIds().length)event.suggestions=suggestionIds();
  await api('reviews/feedback',event,signal);
  if(!data.feedback.some(f=>f.id===event.id))data.feedback.push(event);
}
async function recordGrade(kind,value){
  if(busy)return;busy=true;render();
  try{
    await feedback(crypto.randomUUID(),kind,value);
    status(kind==='scope'?(value==='clear'?'Comparison reopened.':'Comparison excluded from preference grading.'):'Grade saved to revision '+number(selected.id)+'.');
  }
  catch(err){status(err.message);}finally{busy=false;render();}
}
async function saveComment(){
  if(busy)return;
  finishDictation($('words'));
  const field=$('words'),text=field.value.trim();
  if(!text){field.focus();return;}
  busy=true;render();
  try{
    await feedback(crypto.randomUUID(),'comment',text);
    field.value='';clearDraft();
    status('Comment saved to revision '+number(selected.id)+'.');
  }catch(error){status(error.message);}finally{busy=false;render();}
}

function interruptible(promise,signal){
  return new Promise((resolve,reject)=>{
    const abort=()=>reject(signal.reason);
    if(signal.aborted)abort();
    else signal.addEventListener('abort',abort,{once:true});
    promise.then(resolve,reject).finally(()=>signal.removeEventListener('abort',abort));
  });
}

async function drawFigure({first=false,repair=''}={}){
  if(busy||drawing)return;
  const field=$(first?'newPrompt':'words');
  finishDictation(field);
  const text=field.value.trim()||(repair&&!first?'Complete the original figure and repair the rejected panel layout.':'');
  if(!text){field.focus();return;}
  const source=selected,{id:parent}=source,id=crypto.randomUUID();
  const before=first?[]:source.scene;
  const title=first?'New figure':data.title;
  const report=first?message=>{$('newStatus').textContent=message;}:status;
  const key=first?firstDraft:draftKey(parent),used=first?[]:suggestionIds();
  const controller=new AbortController(),signal=controller.signal;
  localStorage.setItem(key,text);
  // Give each attempt its own SVG so late image decoding cannot paint over a newer attempt.
  const surface=$(first?'firstLive':'live'),live=surface.cloneNode(false);
  live.hidden=true;surface.replaceWith(live);
  const job={first,parent:first?null:parent,controller,changed:false,saving:false,message:'Waiting for Sol…'};
  drawing=job;render();report(job.message);
  let idle,overall,requested=false,saved=false,sawCommand=false,partialReason='';
  const stop=(message)=>controller.abort(Error(message));
  const activity=()=>{
    clearTimeout(idle);
    idle=setTimeout(()=>stop('No drawing progress for 60 seconds.'),DRAW_IDLE_MS);
  };
  const clearTimers=()=>{clearTimeout(idle);clearTimeout(overall);};
  const reload=async()=>{
    const fresh=await (await api(endpoint)).json();
    for(const event of data.feedback){
      if(!fresh.feedback.some(item=>item.id===event.id))fresh.feedback.push(event);
    }
    data=fresh;selected=data.revisions.find(r=>r.id===selected.id)||selected;
  };
  overall=setTimeout(()=>stop('Drawing reached the three-minute limit.'),DRAW_LIMIT_MS);
  const scene=new Map(before.map(p=>[p.id,p]));
  const rejected=new Map();
  function reject(command,message){
    rejected.set(command.id||Symbol(),{command,message});
    job.message='A drawing command was rejected. Waiting for the rest of the response…';
    report(job.message);render();
  }
  function recordFirstOutcome(state,detail,layoutContext=''){
    void api('reviews/draw-outcome',{room:id,id,first:true,state,detail:detail.slice(0,2000),layoutContext})
      .catch(error=>console.error('Could not record first-draw result',error));
  }
  const changed=()=>job.changed&&scene.size&&JSON.stringify([...scene.values()])!==JSON.stringify(before);
  try{
    let recent=[],preview;
    if(!first){
      await feedback(id,'request',text,AbortSignal.any([signal,AbortSignal.timeout(15000)]));
      requested=true;
      recent=revisionContext(data,lineageFor(source),id);
      const titleEvent=(data.machineEvents||[]).filter(e=>e.revision===parent&&e.kind==='machine-title-end').at(-1);
      const titleReview=titleEvent&&JSON.parse(titleEvent.value).review;
      if(titleReview?.verdict==='revise')recent.push('Editorial headline check: '+titleReview.reason+' Suggested title: '+titleReview.replacement);
      preview=await interruptible(previewPng(imageUrl(parent)),signal);
    }
    if(repair){
      recent.push(layoutGuidance);
      if(!recent.includes(repair))recent.push(repair);
    }
    const plate=new Plate(live);
    activity();
    try{
      const res=await api('turn',{session:id,reviewRoom:first?id:room,provider,model,text,studio:true,
        recent:recent.length?recent.join('\n').slice(-48000).split('\n'):[],
        originalObjective:first?text:data.originalObjective||data.prompt,scene:before,preview},signal);
      const reader=res.body.pipeThrough(new TextDecoderStream()).getReader();
      let tail='',done=false,correcting='';
      try{
        while(!done){
          const part=await reader.read();
          if(part.value)activity();
          tail+=part.value||'';
          const lines=tail.split('\n');tail=lines.pop();
          if(part.done&&tail){lines.push(tail);tail='';}
          for(const line of lines.filter(s=>s.trim())){
            const event=JSON.parse(line);
            if(event.type==='error')throw Error(event.message);
            if(event.type==='done'){done=true;break;}
            if(event.type==='rejected'){
              reject(event.command,event.message);
              continue;
            }
            if(event.type==='retry'){
              // The machine check found defects in the figure on screen. One redraw is under way.
              if(event.state==='started'){
                const n=event.hard.length+event.soft.length;
                correcting=`The machine check found ${n} defect${n===1?'':'s'}. Sol is drawing the figure once more…`;
                job.message=correcting;render();report(job.message);
              }else if(event.state==='again'){
                // The redraw gave no figure. The first figure stays on screen while Sol tries once more.
                correcting='The redraw could not be drawn. Sol is trying once more…';
                job.message=correcting;render();report(job.message);
              }
              continue;
            }
            if(event.type==='modelText'){
              job.message=correcting||'Sol is generating a drawing…';
              render();report(job.message);
            }
            if(event.type==='command'){
              sawCommand=true;
              if(event.redraw&&correcting){rejected.clear();correcting='';}
              try{checkPanelLayout(event.command,event.svg);}
              catch(error){
                if(!error?.message?.startsWith('Label layout:'))throw error;
                reject(event.command,error.message);continue;
              }
              rejected.delete(event.command.id);
              const nextScene=new Map(scene);
              if(!apply(nextScene,event.command))continue;
              await interruptible(plate.update(nextScene,title,event.command,event.svg),signal);
              scene.clear();
              for(const [key,panel] of nextScene)scene.set(key,panel);
              job.changed=true;showDrawing();
            }
          }
          if(part.done)break;
        }
      }finally{
        void reader.cancel().catch(()=>{});
      }
      if(!done)throw Error('The response ended before the drawing stream completed.');
      if(rejected.size)throw Error([...rejected.values()][0].message);
    }catch(error){
      if(!changed())throw error;
      partialReason=String(signal.reason?.message||error.message||error).slice(0,1600);
    }
    clearTimers();
    job.saving=true;job.message='Saving drawing result…';render();report(job.message);
    if(changed()){
      const png=await interruptible(snapshotPng(plate),AbortSignal.timeout(15000));
      const panels=[...scene.values()];
      const layoutContext=rejected.size?layoutContextFor(rejected):'';
      if(first){
        const heading=panels.find(panel=>panel.headline)?.headline||panels[0].title||text.split('\n')[0];
        try{
          await api('reviews/create',{room:id,title:heading.slice(0,180),prompt:text,model,partialReason,layoutContext,scene:panels,png});
        }catch(error){
          const existing=await api('reviews?room='+encodeURIComponent(id)).catch(()=>null);
          if(!existing)throw error;
        }
        if(localStorage.getItem(key)===text){clearDraft(key);saveFirstFailure(null);}
        location.assign(roomUrl(id));
        return;
      }
      try{
        await api('reviews/revision',{room,id,parent,text,model,partialReason,layoutContext,scene:panels,png});
      }catch(error){
        await reload().catch(()=>{});
        if(!data.revisions.some(r=>r.id===id))throw error;
      }
      saved=true;
      if(partialReason){
        localStorage.setItem(draftKey(id),text);
        localStorage.setItem(draftKey(id)+'.suggestions',JSON.stringify(used));
      }else if(localStorage.getItem(key)===text){
        clearDraft(key);
      }
      await reload();
      if(selected.id===parent)select(id);
      status((partialReason?'Partial revision ':'Revision ')+number(id)+' saved.'+(partialReason?' '+partialReason:''));
    }else{
      const detail=sawCommand?'No new figure. The returned commands made no visible change. Your request is saved.':
        'No new figure. The response ended without a drawing command. Your request is saved.';
      if(!first){
        await api('reviews/draw-outcome',{room,id,state:'no-change',detail});
        await reload();
      }
      report(detail);
      if(first){
        saveFirstFailure({prompt:text,message:detail,layoutContext:''});
        recordFirstOutcome('no-change',detail);
      }
    }
  }catch(error){
    clearTimers();
    let detail=(saved?'Figure saved. Refresh failed: ':'No new figure. ')+(signal.reason?.message||error.message);
    if(requested&&!saved){
      try{
        const layoutContext=rejected.size?layoutContextFor(rejected):'';
        await api('reviews/draw-outcome',{room,id,state:'failed',detail,layoutContext});
        await reload();
      }catch(saveError){detail+=' Could not confirm the saved outcome: '+saveError.message;}
    }
    if(first){
      if(rejected.size&&!detail.includes('Label layout:'))detail+=' '+[...rejected.values()][0].message;
      detail+=' Your prompt is saved.';
      const layoutContext=rejected.size?layoutContextFor(rejected):'';
      saveFirstFailure({prompt:text,message:detail,layoutContext});
      recordFirstOutcome('failed',detail,layoutContext);
    }
    report(detail);
  }finally{
    clearTimers();
    drawing=null;showDrawing();render();
  }
}
$('stopFirst').onclick=$('stopDraw').onclick=()=>{
  if(drawing&&!drawing.saving){
    drawing.controller.abort(Error('Drawing stopped.'));
    $('stopDraw').disabled=$('stopFirst').disabled=true;
  }
};
$('suggest').onclick=async()=>{
  if(busy)return;
  finishDictation($('words'));busy=true;render();status('Reviewing this figure and your draft…');
  try{
    const res=await (await api('reviews/suggest-edit',{room,id:selected.id,focus:$('words').value,model:reviewer},AbortSignal.timeout(120000))).json();
    data=await (await api(endpoint)).json();
    status(res.status==='pending'?'Visual review is running. Check again shortly.':
           res.status==='failed'?'Visual review failed. Your draft is saved.':'Visual review ready.');
  }catch(err){status('Visual review unavailable · '+err.message);}finally{busy=false;render();}
};
$('words').oninput=()=>{if($('words').value)localStorage.setItem(draftKey(),$('words').value);else clearDraft();};
$('compose').onsubmit=e=>{e.preventDefault();drawFigure();};$('note').onclick=saveComment;
$('startFigure').onsubmit=e=>{
  e.preventDefault();
  const prior=firstFailure?.prompt===$('newPrompt').value.trim()?firstFailure:null;
  drawFigure({first:true,repair:prior?.layoutContext||''});
};
$('retryFirst').onclick=()=>{
  const repair=firstFailure?.layoutContext||(!firstFailure?.message?'Use a simpler layout with more space for each label.':'');
  drawFigure({first:true,repair});
};
$('compare').onclick=()=>{
  const panel=$('comparison');panel.hidden=!panel.hidden;$('paperView').hidden=!panel.hidden;panel.replaceChildren();
  if(!panel.hidden)for(const id of [selected.parent,selected.id]){
    const box=make('figure'),img=make('img');img.src=imageUrl(id);img.alt='Revision '+number(id);
    img.onclick=()=>{$('zoomImage').src=img.src;$('zoom').showModal();};
    box.append(make('figcaption','Revision '+number(id)),img);panel.append(box);
  }
  render();
};
$('expand').onclick=$('figure').onclick=()=>{$('zoomImage').src=imageUrl(selected.id);$('zoom').showModal();};
$('zoomImage').onclick=$('close').onclick=()=>$('zoom').close();
window.addEventListener('pagehide',()=>finishDictation());
function showDataCase(report){
  $('reviewNav').classList.remove('selected');$('reviewNav').removeAttribute('aria-current');
  $('reportingNav').classList.add('selected');$('reportingNav').setAttribute('aria-current','page');
  $('caseNav').hidden=false;
  $('caseProgress').textContent='Case '+report.number+' of '+report.count;
  for(const [id,target] of [['previousCase',report.previousRoom],['nextCase',report.nextRoom]]){
    $(id).hidden=!target;
    if(target)$(id).href=roomUrl(target);
  }
  $('exportNext').hidden=!report.nextRoom;
  $('casePrompt').hidden=false;$('casePromptText').textContent=data.originalObjective||data.prompt;
  const ref=$('referenceFigure'),url='/api/reviews/reference?case='+encodeURIComponent(report.id);
  ref.src=url;ref.alt=report.reference.figure;
  const credit=$('referenceCredit');
  credit.textContent=report.reference.credit+(report.reference.source?' · ':'');
  if(report.reference.source){
    const link=make('a','Source');link.href=report.reference.source;link.target='_blank';link.rel='noopener';
    credit.append(link);
  }
  const toggle=$('toggleReference');toggle.hidden=false;
  function setReference(visible){
    $('referencePanel').hidden=!visible;
    $('figurePair').classList.toggle('with-reference',visible);
    $('drawingLabel').hidden=!visible;
    toggle.setAttribute('aria-expanded',String(visible));
    toggle.textContent=visible?'Hide reference':'Show reference';
  }
  setReference(true);
  toggle.onclick=()=>setReference($('referencePanel').hidden);
  $('expandReference').onclick=()=>{$('zoomImage').src=url;$('zoom').showModal();};
}
async function open(){
  const [detail,settings]=await Promise.all([endpoint,'status'].map(async p=>(await api(p)).json()));
  data=detail;$('brand').textContent=settings.name;
  const drawers=settings.drawers||[], drawerKey='autofig.review.drawer';
  const choose=id=>{
    const d=drawers.find(x=>x.id===id&&x.connected)||drawers.find(x=>x.id===settings.defaultDrawer&&x.connected)||drawers.find(x=>x.connected);
    if(d){model=d.id;provider=d.provider;}
  };
  choose(localStorage.getItem(drawerKey));
  $('drawer').replaceChildren(...drawers.map(d=>{
    const option=make('option',d.name+(d.connected?'':' (not connected)'));
    option.value=d.id;option.disabled=!d.connected;option.selected=d.id===model;return option;
  }));
  $('drawer').onchange=()=>{choose($('drawer').value);localStorage.setItem(drawerKey,model);};
  if(data.automatedChain){
    const grading=document.querySelector('.grading'),optional=make('details');
    grading.before(optional);optional.append(make('summary','Optional detailed grade'),grading);
  }
  if(data.dataCase)showDataCase(data.dataCase);
  setupLibrary({$,make,api,roomUrl});
  async function exportReview(next){
    const button=$('export'),advance=$('exportNext');
    button.disabled=true;advance.disabled=true;
    try{
      const message=await saveExport({kind:'review',room});button.title=message;status(message);
      if(next)location.assign(roomUrl(next));
    }catch(err){status(err.message);}
    finally{button.disabled=false;advance.disabled=busy||!!drawing;}
  }
  $('export').onclick=()=>exportReview();
  $('exportNext').onclick=()=>exportReview(data.dataCase?.nextRoom);
  addMicrophone($('words'),$('micActions'),'Review feedback');
  addMicrophone($('newPrompt'),$('newMicActions'),'Figure prompt');
  $('newPrompt').value=localStorage.getItem(firstDraft)||'';
  try{firstFailure=JSON.parse(localStorage.getItem(firstFailureKey)||'null');}catch{}
  const firstPrompt=$('newPrompt').value.trim();
  if(firstPrompt){
    $('newFigure').open=!params.has('room')||data.originalObjective!==firstPrompt;
    if(firstFailure?.prompt===firstPrompt)$('newStatus').textContent=firstFailure.message;
    else firstFailure={prompt:firstPrompt,layoutContext:''};
  }
  $('newPrompt').oninput=()=>{
    localStorage.setItem(firstDraft,$('newPrompt').value);
    $('newStatus').textContent=firstFailure?.prompt===$('newPrompt').value.trim()?firstFailure.message||'':'';
    showFirstRetry();
  };
  $('connect').hidden=settings.connected;
  $('connect').onclick=async()=>{
    const popup=window.open('about:blank','_blank');
    if(popup)popup.opener=null;
    try{
      const {url}=await (await api('login',{})).json();
      if(popup)popup.location=url;else location.assign(url);
    }catch(err){popup?.close();status(err.message);}
  };
  window.addEventListener('focus',async()=>{
    try{$('connect').hidden=(await (await api('status')).json()).connected;}
    catch(err){status(err.message);}
  });
  select(params.get('v'));
  if(selected.parent&&params.get('compare')==='1')$('compare').click();
}
await open();
