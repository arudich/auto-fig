import {revisionContext} from './review-context.js';
import {saveExport} from './project-exports.js';
import {Plate} from './plates.js';
import {apply} from './scene.js';
import {dictationControls} from './dictation.js';
import {snapshotPng,previewPng} from './review-image.js';

const $=id=>document.getElementById(id);
const make=(tag,text='',cls='')=>{
  const el=document.createElement(tag);el.textContent=text;if(cls)el.className=cls;return el;
};
const status=text=>{$('status').textContent=text;};
async function api(path,data){
  const res=await fetch('/api/'+path,data?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}:{});
  if(!res.ok){const body=await res.json().catch(()=>({}));throw Error(body.error||res.statusText);}
  return res;
}
const params=new URLSearchParams(location.search),room=params.get('room')||'graph-diffusion';
const endpoint='reviews?room='+encodeURIComponent(room);
const {finishDictation,addMicrophone}=dictationControls(make,api,status);
let data,selected,busy=false,model='gpt-6-luna';
let reviewer='gpt-6-luna';
const names={'gpt-6-luna':'Luna','gpt-6.1-terra':'Terra','gpt-6.2-sol':'Sol'};
const pick=(box,text,on,handler)=>{
  const b=make('button',text,'grade-option');b.type='button';b.setAttribute('aria-pressed',String(on));
  b.disabled=busy;b.onclick=handler;box.append(b);return b;
};
const imageUrl=id=>'/api/'+endpoint+'&image='+encodeURIComponent(id);
const number=id=>data.revisions.findIndex(r=>r.id===id)+1;
const suggestionIds=()=>JSON.parse(localStorage.getItem(draftKey()+'.suggestions')||'[]');
const clearDraft=()=>{localStorage.removeItem(draftKey());localStorage.removeItem(draftKey()+'.suggestions');};
const draftKey=()=>JSON.stringify(['autofig.review.draft',room,selected.id]);
function addEntry(title,body){
  const div=make('div','','entry');div.append(make('strong',title),document.createTextNode(body));$('logbook').append(div);
}
function select(id){
  finishDictation();
  selected=data.revisions.find(r=>r.id===id)||data.revisions.at(-1);
  const url=new URL(location.href);url.searchParams.set('room',room);url.searchParams.set('v',selected.id);history.replaceState(null,'',url);
  $('words').value=localStorage.getItem(draftKey())||'';
  $('figure').src=imageUrl(selected.id);$('figure').hidden=false;$('live').hidden=true;
  $('comparison').hidden=true;$('paperView').hidden=false;
  render();
}
function lineage(){
  const path=[];let r=selected;
  while(r){path.unshift(r);r=data.revisions.find(p=>p.id===r.parent);}
  return path;
}
function render(){
  $('title').textContent=data.title;
  $('version').textContent='Revision '+number(selected.id)+' · '+(names[selected.model]||selected.model);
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
  const records=(data.machineEvents||[]).map(f=>({...JSON.parse(f.value),eventId:f.id,kind:f.kind,revision:f.revision}));
  const choices=$('reviewerChoices');choices.replaceChildren(make('span','Reviewer'));
  for(const m of ['gpt-6-luna','gpt-6.2-sol']){
    const choice=pick(choices,names[m],reviewer===m,()=>{reviewer=m;render();});choice.type='button';
  }
  const suggestion=records.filter(e=>e.kind==='machine-design-end'&&e.revision===selected.id&&e.model===reviewer).at(-1);
  const designBox=$('designReview');designBox.replaceChildren();
  if(suggestion?.review){
    const r=suggestion.review;
    designBox.append(make('strong',r.decision==='finish'?'Reviewer would keep this figure':names[reviewer]+'’s suggested edit'),
      make('p',r.observation));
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
  notice.hidden=!partial&&(!request||saved);
  if(!notice.hidden) notice.textContent=partial?partial.detail:attempt?(names[start?.model]||start?.model||'Drawer')+' · '+attempt.detail:
    (busy?'Drawing this revision…':'Request recorded. No saved figure or final outcome for this attempt.');
  const audit=records.filter(r=>r.revision===selected.id&&r.kind==='machine-title-end').at(-1);
  const checking=records.some(r=>r.revision===selected.id&&r.kind==='machine-title-start');
  $('titleCheck').hidden=false;
  if(!audit){
    if(checking) $('titleCheck').textContent='Headline review requested. No verdict recorded yet.';
    else {
      const button=make('button','Check headline','secondary');button.disabled=busy;
      button.onclick=async()=>{
        const id=selected.id;button.disabled=true;button.textContent='Checking headline…';
        try{await api('reviews/check-title',{room,id});data=await (await api(endpoint)).json();render();}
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
  for(const r of lineage()){
    addEntry(r.parent?'Revision '+number(r.id)+' · from '+number(r.parent):'Original prompt',r.text);
    const step=data.automatedChain?.stages.find(s=>s.id===r.id);
    if(step?.critique)addEntry(data.automatedChain.critic.toUpperCase()+' critic · '+number(r.id),step.critique.observation+'\n'+step.critique.instruction);
    for(const f of data.feedback.filter(f=>f.revision===r.id&&['request','comment'].includes(f.kind))){
      // Successful requests are already the next revision's transcript entry.
      if(f.kind==='request'&&lineage().some(x=>x.id===f.id))continue;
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
  $('models').replaceChildren(make('span','Draw with'));
  for(const [id,name] of Object.entries(names))pick($('models'),name,id===model,()=>{model=id;render();});
  for(const id of ['words','note','revise','expand','suggest'])$(id).disabled=busy;
  for(const b of $('micActions').querySelectorAll('button'))b.disabled=busy;
}
async function feedback(id,kind,value){
  const event={id,revision:selected.id,room,kind,value,...(kind==='request'?{model}:{})};
  if(['request','comment'].includes(kind)&&suggestionIds().length)event.suggestions=suggestionIds();
  await api('reviews/feedback',event);data.feedback.push(event);
}
async function recordGrade(kind,value){
  if(busy)return;busy=true;render();
  try{
    await feedback(crypto.randomUUID(),kind,value);
    status(kind==='scope'?(value==='clear'?'Comparison reopened.':'Comparison excluded from preference grading.'):'Grade saved to revision '+number(selected.id)+'.');
  }
  catch(err){status(err.message);}finally{busy=false;render();}
}
async function edit(draw){
  if(busy)return;
  finishDictation($('words'));
  const text=$('words').value.trim();if(!text){$('words').focus();return;}
  const parent=selected.id,id=crypto.randomUUID();
  busy=true;render();
  let requested=false,saved=false;
  try{
    await feedback(id,draw?'request':'comment',text);
    requested=draw;
    if(draw){
      $('comparison').hidden=true;$('paperView').hidden=false;
      status('Drawing from revision '+number(parent)+'…');
      const recent=revisionContext(data,lineage(),id);
      const titleEvent=(data.machineEvents||[]).filter(e=>e.revision===parent&&e.kind==='machine-title-end').at(-1);
      const titleReview=titleEvent&&JSON.parse(titleEvent.value).review;
      if(titleReview?.verdict==='revise')recent.push('Editorial headline check: '+titleReview.reason+' Suggested title: '+titleReview.replacement);
      let scene=new Map(selected.scene.map(p=>[p.id,p]));
      const payload={session:id,reviewRoom:room,provider:'direct',model,text,recent:recent.join('\n').slice(-48000).split('\n'),
        originalObjective:data.originalObjective||data.prompt,
        scene:selected.scene,preview:await previewPng(imageUrl(parent))};
      const res=await api('turn',payload),reader=res.body.pipeThrough(new TextDecoderStream()).getReader();
      const plate=new Plate($('live'));let tail='',done=false,changed=false,sawCommand=false,partialReason='';
      try{while(true){
        const part=await reader.read();tail+=part.value||'';
        const lines=tail.split('\n');tail=lines.pop();
        if(part.done&&tail){lines.push(tail);tail='';}
        for(const line of lines.filter(s=>s.trim())){
          const event=JSON.parse(line);
          if(event.type==='error')throw Error(event.message);
          if(event.type==='done')done=true;
          if(event.type==='command')sawCommand=true;
          if(event.type==='command'){
            const nextScene=new Map(scene);
            if(!apply(nextScene,event.command))continue;
            await plate.update(nextScene,data.title,event.command,event.svg);
            scene=nextScene;
            $('figure').hidden=true;$('live').hidden=false;changed=true;
          }
        }
        if(part.done)break;
      }
      if(!done)throw Error('The response ended before the drawing stream completed.');
      }catch(error){
        if(!changed||!scene.size||JSON.stringify([...scene.values()])===JSON.stringify(selected.scene))throw error;
        partialReason=String(error.message||error).slice(0,1600);
      }
      if(changed&&scene.size&&JSON.stringify([...scene.values()])!==JSON.stringify(selected.scene)){
        await api('reviews/revision',{room,id,parent,text,model,partialReason,scene:[...scene.values()],png:await snapshotPng(plate)});
        saved=true;
        const used=suggestionIds();if(!partialReason)clearDraft();
        data=await (await api(endpoint)).json();select(id);
        if(partialReason){$('words').value=text;localStorage.setItem(draftKey(),text);localStorage.setItem(draftKey()+'.suggestions',JSON.stringify(used));}
        status((partialReason?'Partial revision ':'Revision ')+number(id)+' saved.'+(partialReason?' '+partialReason:''));
        api('reviews/check-title',{room,id}).then(async()=>{
          data=await (await api(endpoint)).json();render();
        }).catch(err=>status('Figure saved. Headline check unavailable: '+err.message));
        if(partialReason)return;
      }else{
        const detail=sawCommand?'No new figure. The returned commands made no visible change. Your request is saved.':'No new figure. The response ended without a drawing command. Your request is saved.';
        await api('reviews/draw-outcome',{room,id,state:'no-change',detail});
        data=await (await api(endpoint)).json();select(parent);status(detail);return;
      }
    }else status('Comment saved to revision '+number(parent)+'.');
    $('words').value='';clearDraft();
  }catch(err){
    let detail=(saved?'Figure saved. Refresh failed: ':'No new figure. ')+err.message;
    if(requested&&!saved){
      try{
        await api('reviews/draw-outcome',{room,id,state:'failed',detail});
        data=await (await api(endpoint)).json();
      }catch(saveError){ detail+=' Could not confirm the saved outcome: '+saveError.message; }
    }
    select(saved&&data.revisions.some(r=>r.id===id)?id:parent);status(detail);
  }
  finally{busy=false;render();}
}
$('suggest').onclick=async()=>{
  if(busy)return;
  finishDictation($('words'));busy=true;render();status('Reviewing this figure and your draft…');
  try{
    const res=await (await api('reviews/suggest-edit',{room,id:selected.id,focus:$('words').value,model:reviewer})).json();
    data=await (await api(endpoint)).json();
    status(res.status==='pending'?'Visual review is running. Check again shortly.':
           res.status==='failed'?'Visual review failed. Your draft is saved.':'Visual review ready.');
  }catch(err){status('Visual review unavailable · '+err.message);}finally{busy=false;render();}
};
$('words').oninput=()=>{if($('words').value)localStorage.setItem(draftKey(),$('words').value);else clearDraft();};
$('compose').onsubmit=e=>{e.preventDefault();edit(true);};$('note').onclick=()=>edit(false);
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
async function open(){
  const [list,detail,settings]=await Promise.all(['reviews',endpoint,'status'].map(async p=>(await api(p)).json()));
  data=detail;$('brand').textContent=settings.name;
  if(data.automatedChain){
    const grading=document.querySelector('.grading'),optional=make('details');
    grading.before(optional);optional.append(make('summary','Optional detailed grade'),grading);
  }
  if(list.length>1)for(const item of list){const a=make('a',item.title);a.href='review.html?room='+encodeURIComponent(item.id);$('rooms').append(a);}
  $('export').onclick=async()=>{
    const button=$('export');button.disabled=true;
    try{const message=await saveExport({kind:'review',room});button.title=message;status(message);}
    catch(err){status(err.message);}finally{button.disabled=false;}
  };
  addMicrophone($('words'),$('micActions'),'Review feedback');
  select(params.get('v'));if(names[selected.model])model=selected.model;render();
  if(selected.parent&&params.get('compare')==='1')$('compare').click();
}
open().catch(err=>{status(err.message);$('compose').hidden=true;});
