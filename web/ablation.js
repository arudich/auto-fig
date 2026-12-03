// Results page for a library ablation: one summary row per contract and drawer, then every attempt per prompt.
const $=id=>document.getElementById(id);
const el=(tag,props={},...kids)=>{const n=Object.assign(document.createElement(tag),props);n.append(...kids);return n;};
const ARMS={studio:'Studio contract (refined core + approved rules)',current:'Block contract',core3:'Refined core + compute line',core2:'Refined core',core:'Short core',primitives:'Primitives only'};
const MODELS={claude:'Claude',sol:'Sol'};
// A study can draw an arm of its own, such as a frozen earlier contract. It is shown under the study's label or its own name.
const armName=a=>data?.notes?.armLabels?.[a]||ARMS[a]||a;
const armsOf=runs=>[...new Set([...Object.keys(ARMS),...runs.map(r=>r.arm)])].filter(a=>runs.some(r=>r.arm===a));
const GRADES={clear:'clear',harder:'harder to read',missing:'missing evidence',none:'no figure'};
const median=v=>{const s=[...v].sort((a,b)=>a-b);return s.length?(s[(s.length-1)>>1]+s[s.length>>1])/2:null;};
const fmt=n=>n==null?'—':Math.round(n).toLocaleString('en-US');
const why=run=>(run.rejected[0]||run.error||'').split('\n')[0];
let data;

async function load(study){
  const query=study?'?study='+encodeURIComponent(study):'';
  data=await (await fetch('api/ablation'+query)).json();
  if(data.error){$('title').textContent=data.error;return;}
  history.replaceState(null,'','?study='+encodeURIComponent(data.study));
  $('glanceLink').href='glance.html?study='+encodeURIComponent(data.study);
  $('study').replaceChildren(...data.studies.map(s=>el('option',{value:s,textContent:s,selected:s===data.study})));
  const n=data.notes;
  $('title').textContent=n.title||data.study;
  $('question').textContent=n.question||'';
  $('findings').replaceChildren(...(n.findings||[]).map(t=>el('li',{textContent:t})));
  $('limits').replaceChildren(...(n.limits||[]).map(t=>el('li',{textContent:t})));
  $('summaryFigure').hidden=!n.summary;
  if(n.summary){
    const src=`api/ablation/png?study=${encodeURIComponent(data.study)}&run=${encodeURIComponent(n.summary.run)}`;
    $('summaryImg').src=src;$('summaryCaption').textContent=n.summary.caption||'';
    $('summaryButton').onclick=()=>{$('zoomImg').src=src;$('zoomLink').href=src;$('zoom').showModal();};
  }
  summary();prompts();
}

function summary(){
  const live=data.runs.filter(r=>!r.replayOf), grades=data.notes.grades||{};
  const arms=armsOf(live);
  const rows=[];
  for(const model of Object.keys(MODELS))for(const arm of arms){
    const v=live.filter(r=>r.model===model&&r.arm===arm);if(!v.length)continue;
    const replayed=data.runs.filter(r=>r.replayOf&&r.model===model&&r.arm===arm&&r.figure).length;
    const cost=v.filter(r=>r.costUsd!=null).map(r=>r.costUsd);
    rows.push({model,arm,n:v.length,figures:v.filter(r=>r.figure).length,replayed,
      clear:v.filter(r=>grades[r.run]?.grade==='clear').length,graded:v.filter(r=>grades[r.run]).length,
      input:median(v.map(r=>r.tokens.input)),output:median(v.map(r=>r.tokens.output)),
      seconds:median(v.map(r=>r.totalMs/1000)),code:median(v.map(r=>r.codeChars)),
      cost:cost.length?cost.reduce((a,b)=>a+b,0)/cost.length:null,
      glance:v.map(r=>(data.glances[r.run]||data.glances[r.run+'--replay'])?.score).filter(Boolean)});
  }
  const max=k=>Math.max(...rows.map(r=>r[k]||0));
  const bar=(row,k,text)=>{const td=el('td',{className:'num'});td.append(el('span',{className:'bar'}),text);td.firstChild.style.width=Math.round(90*(row[k]||0)/max(k))+'px';return td;};
  const head=el('tr',{},...['Drawer','Contract','Figure on first draw','After renderer fixes (offline replay)','Clear (my reading)','Your glance score (out of 5)','Seconds','Output tokens','Input tokens','Code characters','Claude cost per draw'].map(t=>el('th',{textContent:t})));
  $('summary').replaceChildren(head,...rows.map((r,i)=>el('tr',{className:r.model+(i&&rows[i-1].model!==r.model?' gap':'')},
    el('td',{textContent:MODELS[r.model]}),el('td',{textContent:armName(r.arm)}),
    el('td',{className:'num',textContent:`${r.figures} of ${r.n}`}),
    el('td',{className:'num',textContent:r.replayed?`${r.figures+r.replayed} of ${r.n}`:'—'}),
    el('td',{className:'num',textContent:r.graded?`${r.clear} of ${r.graded}`:'not graded'}),
    el('td',{className:'num',textContent:r.glance.length?`${(r.glance.reduce((a,b)=>a+b,0)/r.glance.length).toFixed(1)} mean · ${r.glance.filter(s=>s===5).length} of ${r.glance.length} scored 5`:'not scored'}),
    bar(r,'seconds',r.seconds.toFixed(0)+' s'),bar(r,'output',fmt(r.output)),bar(r,'input',fmt(r.input)),bar(r,'code',fmt(r.code)),
    el('td',{className:'num',textContent:r.cost==null?'—':'$'+r.cost.toFixed(3)}))));
}

function figure(run,label){
  const src=`api/ablation/png?study=${encodeURIComponent(data.study)}&run=${encodeURIComponent(run.run)}`;
  const button=el('button',{type:'button',title:'Enlarge'},el('img',{src,loading:'lazy',alt:label}));
  button.onclick=()=>{$('zoomImg').src=src;$('zoomLink').href=src;$('zoom').showModal();};
  return button;
}

function cell(run,replay){
  const box=el('div',{className:'cell'}), grades=data.notes.grades||{};
  if(!run)return el('div',{className:'cell'},el('div',{className:'nofig',textContent:'Not run'}));
  const label=`${MODELS[run.model]}, ${armName(run.arm)}, ${run.prompt}`;
  box.append(run.hasPng?figure(run,label):el('div',{className:'nofig',textContent:'No figure. '+why(run)}));
  const g=grades[run.run], meta=el('div',{className:'meta'});
  if(run.replayOf)meta.append('Renderer replay of the saved command in '+run.replayOf+'. The numbers below are from the original draw.',el('br'));
  if(g)meta.append(el('span',{className:'tag '+g.grade,textContent:GRADES[g.grade]}),g.note,el('br'));
  const look=data.glances[run.run];
  if(look)meta.append(el('span',{className:'tag glance'+look.score,textContent:`Your glance: ${look.score} of 5`}),look.note?'“'+look.note+'”':'',el('br'));
  meta.append(`${(run.totalMs/1000).toFixed(0)} s · ${fmt(run.tokens.output)} output tokens · ${fmt(run.codeChars)} code characters`+(run.costUsd!=null?` · $${run.costUsd.toFixed(3)}`:''),
    el('br'),run.helpers.length?'Helpers: '+run.helpers.join(', '):'No helper calls');
  box.append(meta);
  if(replay){
    const rg=grades[replay.run], part=el('div',{className:'after-fix'});
    const line=el('p',{},replay.hasPng?'Offline replay of the same command after the renderer fixes. ':'Offline replay still fails: '+why(replay)+' ');
    if(rg)line.append(el('span',{className:'tag '+rg.grade,textContent:GRADES[rg.grade]}),rg.note);
    part.append(line);if(replay.hasPng)part.append(figure(replay,label+' replay'));
    box.append(part);
  }
  return box;
}

function prompts(){
  // A replay whose source draw is in another study is shown as its own figure.
  const live=data.runs.filter(r=>!r.replayOf||!data.runs.some(s=>s.run+'.json'===r.replayOf));
  const arms=armsOf(live);
  const ids=[...new Set(live.map(r=>r.prompt))];
  $('prompts').replaceChildren(...ids.map(id=>{
    const mine=live.filter(r=>r.prompt===id), first=mine[0];
    const section=el('article',{className:'prompt'},el('h2',{textContent:`${id} · ${first.domain||''}`}),
      el('p',{className:'ask',textContent:first.passage}),
      el('p',{className:'infer',textContent:data.notes.inference?.[id]?'The reader should see: '+data.notes.inference[id]:''}));
    const grid=el('div',{className:'grid'});
    const models=Object.keys(MODELS).filter(m=>mine.some(r=>r.model===m));
    const pair=run=>cell(run,run&&data.runs.find(r=>r.replayOf===run.run+'.json'));
    if(arms.length===1){
      // One contract: put the drawers side by side.
      grid.style.setProperty('--arms',models.length);
      grid.append(el('span'),...models.map(m=>el('span',{className:'head',textContent:MODELS[m].toUpperCase()})),
        el('span'),...models.map(m=>pair(mine.find(r=>r.model===m))));
      section.append(grid,judge(id,mine));
      return section;
    }
    grid.style.setProperty('--arms',arms.length);
    grid.append(el('span'),...arms.map(a=>el('span',{className:'head',textContent:armName(a).toUpperCase()})));
    for(const model of models){
      grid.append(el('span',{className:'side',textContent:MODELS[model]}),...arms.map(arm=>{
        return pair(mine.find(r=>r.model===model&&r.arm===arm));
      }));
    }
    section.append(grid,judge(id,mine));
    return section;
  }));
}

function judge(id,runs){
  const select=el('select',{ariaLabel:'Best figure'},el('option',{value:'',textContent:'Best figure (optional)'}),
    ...runs.filter(r=>r.hasPng).map(r=>el('option',{value:r.run,textContent:`${MODELS[r.model]} · ${armName(r.arm)}`})),
    el('option',{value:'none',textContent:'None of them works'}));
  const note=el('textarea',{rows:2,maxLength:4000,placeholder:'Your notes on these figures, in your own words'});
  const status=el('span',{className:'status'}), saved=el('div',{className:'saved'});
  const show=()=>saved.replaceChildren(...data.judgments.filter(j=>j.prompt===id).map(j=>{
    const run=runs.find(r=>r.run===j.choice);
    return el('p',{},el('b',{textContent:(run?`${MODELS[run.model]} · ${armName(run.arm)}`:j.choice==='none'?'None works':'Note')+': '}),j.note);
  }));
  const form=el('form',{className:'judge'},select,note,el('button',{className:'primary',textContent:'Save note'}),status);
  form.onsubmit=async event=>{
    event.preventDefault();
    const reply=await (await fetch('api/ablation/judge',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({study:data.study,prompt:id,choice:select.value,note:note.value})})).json();
    if(reply.error){status.textContent=reply.error;return;}
    data.judgments.push(reply);note.value='';select.value='';status.textContent='Saved';show();
  };
  show();
  return el('div',{},form,saved);
}

$('study').onchange=()=>load($('study').value);
load(new URLSearchParams(location.search).get('study'));
