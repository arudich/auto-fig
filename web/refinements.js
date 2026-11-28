import {saveExport} from './project-exports.js';
const $=id=>document.getElementById(id);
const make=(tag,text='')=>Object.assign(document.createElement(tag),{textContent:text});
const cap=s=>s[0].toUpperCase()+s.slice(1);
const review=(c,s)=>'review.html?'+new URLSearchParams({room:c.room,v:s.id});
const link=(text,url)=>Object.assign(make('a',text),{href:url});
function show(rows,topic){
  $('topics').replaceChildren();$('chains').replaceChildren();
  const selected=rows.filter(c=>c.topic===topic);
  $('prompt').textContent=selected[0].originalObjective;
  for(const [id,title] of new Map(rows.map(c=>[c.topic,c.title]))){
    const b=make('button',title);b.setAttribute('aria-pressed',String(id===topic));
    b.onclick=()=>{location.hash=id;};$('topics').append(b);
  }
  for(const c of selected){
    const box=make('section');box.className='chain';
    const top=make('div');top.className='heading';
    const variant=c.protocol==='verified'?' · revised guidance':'';
    top.append(make('h2',cap(c.drawer)+' drawer · '+cap(c.critic)+' critic'+variant),link('Review or continue',review(c,c.stages.at(-1))));box.append(top);
    const sequence=make('div');sequence.className='sequence';
    for(const [i,s] of c.stages.entries()){
      const fig=make('section'),img=make('img'),expand=make('button');
      expand.type='button';expand.className='chain-image';expand.title='Expand '+(i?'revision '+i:'original draft');
      img.loading='lazy';img.src='/api/reviews?'+new URLSearchParams({room:c.room,image:s.id});img.alt=c.title+' · '+(i?'revision '+i:'original draft');
      expand.append(img);expand.onclick=()=>{$('zoomImage').src=img.src;$('zoom').showModal();};
      fig.append(link(i?'Revision '+i:'Original draft',review(c,s)),expand);
      if(s.streamWarning)fig.append(make('small','Saved panels from an incomplete stream'));
      if(s.critique){
        const d=make('details');d.append(make('summary',cap(c.critic)+'’s critique'));
        d.append(make('p',s.critique.observation),make('p',s.critique.instruction));fig.append(d);
      }
      sequence.append(fig);
    }
    box.append(sequence,make('small',c.stop));
    if(c.failedAttempts?.length){
      const d=make('details');d.append(make('summary','Unfinished attempts ('+c.failedAttempts.length+')'));
      for(const a of c.failedAttempts)d.append(make('p',a.stage+' · '+a.reason+' · '+a.completedCommands+' complete commands before stopping.'));
      box.append(d);
    }
    if(c.layoutReplay)box.append(link('View corrected formula layout · offline replay of edit 1',review(c,{id:'layout-replay'})));
    if(c.agentAssessment?.winner){
      const d=make('details'),v=c.agentAssessment;
      d.append(make('summary','Independent model assessment'),make('p',cap(v.model.split('-').at(-1))+' · '+({last:'preferred the final revision',draft:'preferred the draft',tie:'tie'}[v.winner])+'. '+v.reason));
      for(const check of c.stepAssessments||[]){
        d.append(make('p',cap(check.model.split('-').at(-1))+' · '+check.order.join(' then ')+' · '+check.winner+'. '+check.reason));
      }
      box.append(d);
    }
    $('chains').append(box);
  }
}
async function open(){
  const res=await fetch('/api/refinements');
  if(!res.ok)throw Error('Could not load saved chains');
  const rows=await res.json();
  if(!rows.length){$('status').textContent='No completed chains yet.';return;}
  const rerender=()=>show(rows,rows.find(c=>c.topic===location.hash.slice(1))?.topic||rows[0].topic);
  rerender();window.onhashchange=rerender;
  $('export').disabled=false;
  $('export').onclick=async()=>{
    let count=0;$('export').disabled=true;
    try{for(const c of rows){await saveExport({kind:'review',room:c.room});count++;}
      $('status').textContent=count+' chains and their review transcripts saved to the project exports folder.';
    }catch(e){$('status').textContent=count+' exports saved. '+e.message;}finally{$('export').disabled=false;}
  };
}
$('zoomImage').onclick=$('close').onclick=()=>$('zoom').close();
fetch('/api/status').then(r=>r.json()).then(s=>{$('brand').textContent=s.name;});
open().catch(e=>{$('status').textContent=e.message;});
