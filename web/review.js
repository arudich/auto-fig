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
const names={'gpt-6-luna':'Luna','gpt-6.1-terra':'Terra','gpt-6.2-sol':'Sol'};
const pick=(box,text,on,handler)=>{
  const b=make('button',text,'grade-option');b.type='button';b.setAttribute('aria-pressed',String(on));
  b.disabled=busy;b.onclick=handler;box.append(b);return b;
};
const imageUrl=id=>'/api/'+endpoint+'&image='+encodeURIComponent(id);
const number=id=>data.revisions.findIndex(r=>r.id===id)+1;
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
  $('logbook').replaceChildren();
  for(const r of lineage()){
    addEntry(r.parent?'Revision '+number(r.id)+' · from '+number(r.parent):'Original prompt',r.text);
    const step=data.automatedChain?.stages.find(s=>s.id===r.id);
    if(step?.critique)addEntry(data.automatedChain.critic.toUpperCase()+' critic · '+number(r.id),step.critique.observation+'\n'+step.critique.instruction);
    for(const f of data.feedback.filter(f=>f.revision===r.id&&['request','comment'].includes(f.kind))){
      // Successful requests are already the next revision's transcript entry.
      if(f.kind==='request'&&lineage().some(x=>x.id===f.id))continue;
      addEntry((f.kind==='comment'?'Comment':'Revision request')+' · '+number(r.id),f.value);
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
  for(const id of ['words','note','revise','expand'])$(id).disabled=busy;
  for(const b of $('micActions').querySelectorAll('button'))b.disabled=busy;
}
async function feedback(id,kind,value){
  const event={id,revision:selected.id,room,kind,value};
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
  try{
    await feedback(id,draw?'request':'comment',text);
    if(draw){
      $('comparison').hidden=true;$('paperView').hidden=false;
      status('Drawing from revision '+number(parent)+'…');
      const recent=lineage().flatMap(r=>{
        const critique=data.automatedChain?.stages.find(s=>s.id===r.id)?.critique;
        return [r.text,...(critique?['Automated critic: '+critique.observation+' '+critique.instruction]:[]),
          ...data.feedback.filter(f=>f.revision===r.id&&f.kind==='comment').map(f=>f.value)];
      });
      const scene=new Map(selected.scene.map(p=>[p.id,p]));
      const payload={session:id,provider:'direct',model,text,recent:recent.join('\n').slice(-48000).split('\n'),
        originalObjective:data.originalObjective||data.prompt,
        scene:selected.scene,preview:await previewPng(imageUrl(parent))};
      const res=await api('turn',payload),reader=res.body.pipeThrough(new TextDecoderStream()).getReader();
      const plate=new Plate($('live'));let tail='',done=false,changed=false;
      while(true){
        const part=await reader.read();tail+=part.value||'';
        const lines=tail.split('\n');tail=lines.pop();
        if(part.done&&tail){lines.push(tail);tail='';}
        for(const line of lines.filter(s=>s.trim())){
          const event=JSON.parse(line);
          if(event.type==='error')throw Error(event.message);
          if(event.type==='done')done=true;
          if(event.type==='command'&&apply(scene,event.command)){
            await plate.update(scene,data.title,event.command,event.svg);
            $('figure').hidden=true;$('live').hidden=false;changed=true;
          }
        }
        if(part.done)break;
      }
      if(!done)throw Error('Revision interrupted. Your request is saved.');
      if(changed&&scene.size){
        await api('reviews/revision',{room,id,parent,text,model,scene:[...scene.values()],png:await snapshotPng(plate)});
        localStorage.removeItem(draftKey());data=await (await api(endpoint)).json();select(id);
        status('Revision '+number(id)+' saved.');
      }else{
        select(parent);status('Your request was saved. The drawer returned no figure to review.');
      }
    }else status('Comment saved to revision '+number(parent)+'.');
    $('words').value='';localStorage.removeItem(draftKey());
  }catch(err){select(parent);status(err.message);}
  finally{busy=false;render();}
}
$('words').oninput=()=>localStorage.setItem(draftKey(),$('words').value);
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
