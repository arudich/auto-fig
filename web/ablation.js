// Results page for a library ablation: one summary row per contract and drawer, then every attempt per prompt.
const $=id=>document.getElementById(id);
const el=(tag,props={},...kids)=>{const n=Object.assign(document.createElement(tag),props);n.append(...kids);return n;};
const ARMS={studio:'Studio contract (refined core + approved rules)',current:'Block contract',core3:'Refined core + compute line',core2:'Refined core',core:'Short core',primitives:'Primitives only'};
const MODELS={claude:'Claude',sol:'Sol'};
// A study can draw an arm of its own, such as a frozen earlier contract. It is shown under the study's label or its own name.
const armName=a=>data?.notes?.armLabels?.[a]||ARMS[a]||a;
// Arms in the order the study's notes give, if they give one, then the built-in ones, then any other.
const armsOf=runs=>[...new Set([...(data?.notes?.armOrder||[]),...Object.keys(ARMS),...runs.map(r=>r.arm)])].filter(a=>runs.some(r=>r.arm===a));
// The summary can count several arms as one row, such as the tries of one redraw arm.
const groupOf=arm=>data?.notes?.armGroups?.[arm]||arm;
// Tries of one way of redrawing that end with the same result of the machine check look alike. The page shows one of each
// result and counts the others, unless the reader asks for every try.
let everyTry=localStorage.getItem('autofig-tries')==='all';
const resultOf=run=>!run.figure?'none':run.outcome?JSON.stringify([run.outcome.then.map(t=>t.status),run.outcome.new.map(j=>run.marks[j].kind)]):null;
function oneOfEach(arms,mine){
  const seen={},more={},shown=[];
  for(const arm of arms){
    const run=mine.find(r=>r.arm===arm&&!r.replayOf), key=run?.retryOf&&data.notes.armGroups?.[arm]&&resultOf(run);
    const id=key&&groupOf(arm)+' '+key;
    if(id&&seen[id]){more[seen[id]]=(more[seen[id]]||0)+1;continue;}
    if(id)seen[id]=arm;
    shown.push(arm);
  }
  return {shown,more};
}
const GRADES={clear:'clear',harder:'harder to read',missing:'missing evidence',none:'no figure'};
const median=v=>{const s=[...v].sort((a,b)=>a-b);return s.length?(s[(s.length-1)>>1]+s[s.length>>1])/2:null;};
const fmt=n=>n==null?'—':Math.round(n).toLocaleString('en-US');
const why=run=>(run.rejected[0]||run.error||'').split('\n')[0];
let data;

// With ?room=ID the page shows how each figure of a review room was drawn, in place of a study.
const ROOM=new URLSearchParams(location.search).get('room');
async function load(study){
  const query=study?'?study='+encodeURIComponent(study):'';
  data=await (await fetch(ROOM?'api/history?room='+encodeURIComponent(ROOM):'api/ablation'+query)).json();
  if(data.error){$('title').textContent=data.error;return;}
  document.body.classList.toggle('history',!!data.history);
  if(data.history){
    document.title='Drawing history';
    $('context').replaceChildren('DRAWING HISTORY · ',el('a',{href:'review.html?room='+encodeURIComponent(ROOM),textContent:'Back to the room'}));
  }else history.replaceState(null,'','?study='+encodeURIComponent(data.study));
  if(!data.history){
    $('glanceLink').href='glance.html?study='+encodeURIComponent(data.study);
    $('study').replaceChildren(...data.studies.map(s=>el('option',{value:s,textContent:s,selected:s===data.study})));
  }
  const n=data.notes;
  $('title').textContent=n.title||data.study;
  $('question').textContent=n.question||'';
  $('findings').replaceChildren(...(n.findings||[]).map(t=>el('li',{textContent:t})));
  $('limits').replaceChildren(...(n.limits||[]).map(t=>el('li',{textContent:t})));
  $('summaryFigure').hidden=!n.summary;
  if(n.summary){
    const src=`api/ablation/png?study=${encodeURIComponent(data.study)}&run=${encodeURIComponent(n.summary.run)}`;
    $('summaryImg').src=src;$('summaryCaption').textContent=n.summary.caption||'';
    $('summaryButton').onclick=()=>enlarge(el('img',{src,alt:'Summary of the study'}),src);
  }
  $('reading').hidden=!(n.findings?.length||n.limits?.length);
  $('summarySection').hidden=!!data.history;
  if(!data.history)summary();
  prompts();
  if(data.history&&!data.runs.length)$('prompts').append(el('p',{className:'fine',textContent:'This room has no drawing record yet. Each figure drawn from now on keeps one.'}));
  if(location.hash)document.getElementById(decodeURIComponent(location.hash.slice(1)))?.scrollIntoView();
}

function summary(){
  const live=data.runs.filter(r=>!r.replayOf), grades=data.notes.grades||{};
  const arms=[...new Set(armsOf(live).map(groupOf))];
  const rows=[];
  for(const model of Object.keys(MODELS))for(const arm of arms){
    const v=live.filter(r=>r.model===model&&groupOf(r.arm)===arm);if(!v.length)continue;
    const replayed=data.runs.filter(r=>r.replayOf&&r.model===model&&groupOf(r.arm)===arm&&r.figure).length;
    const cost=v.filter(r=>r.costUsd!=null).map(r=>r.costUsd);
    rows.push({model,arm,n:v.length,figures:v.filter(r=>r.figure).length,replayed,
      clear:v.filter(r=>grades[r.run]?.grade==='clear').length,graded:v.filter(r=>grades[r.run]).length,
      input:median(v.map(r=>r.tokens.input)),output:median(v.map(r=>r.tokens.output)),
      seconds:median(v.map(r=>r.totalMs/1000)),code:median(v.map(r=>r.codeChars)),
      cost:cost.length?cost.reduce((a,b)=>a+b,0)/cost.length:null,
      glance:v.map(r=>(data.glances[r.run]||data.glances[r.run+'--replay'])?.score).filter(Boolean),
      // For a redraw arm: what became of the places flagged in the first draws. For a first-draw arm: how many were flagged.
      // A redraw with no figure fixed nothing: its first draw's places still count.
      redraws:v.filter(r=>firstOf(r)?.marks).length,asked:v.reduce((n,r)=>n+(firstOf(r)?.marks?.length||0),0),
      fixed:v.reduce((n,r)=>n+(r.outcome?.then.filter(t=>t.status==='fixed').length||0),0),added:v.reduce((n,r)=>n+(r.outcome?.new.length||0),0),
      flagged:v.reduce((n,r)=>n+(r.marks?.length||0),0),checked:v.filter(r=>r.marks).length,
      edits:v.filter(r=>r.figure&&r.replyOp?.startsWith('edit')).length});
  }
  const max=k=>Math.max(...rows.map(r=>r[k]||0));
  const bar=(row,k,text)=>{const td=el('td',{className:'num'});td.append(el('span',{className:'bar'}),text);td.firstChild.style.width=Math.round(90*(row[k]||0)/max(k))+'px';return td;};
  // A study of redraws also says what the machine check finds before and after, and how the drawer answered.
  const redrawn=rows.some(r=>r.redraws), edited=rows.some(r=>r.edits);
  const head=el('tr',{},...['Drawer','Contract','Figure drawn',...(redrawn?['Flagged places fixed (machine check)']:[]),...(edited?['Answered with an edit']:[]),'After renderer fixes (offline replay)','Clear (my reading)','Your glance score (out of 5)','Seconds','Output tokens','Input tokens','Code characters','Claude cost per draw'].map(t=>el('th',{textContent:t})));
  const fixed=r=>r.redraws?`${r.fixed} of ${r.asked}`+(r.added?` · ${r.added} new`:''):r.checked?`${r.flagged} flagged`:'—';
  $('summary').replaceChildren(head,...rows.map((r,i)=>el('tr',{className:r.model+(i&&rows[i-1].model!==r.model?' gap':'')},
    el('td',{textContent:MODELS[r.model]}),el('td',{textContent:data.notes.armLabels?.[r.arm]||ARMS[r.arm]||r.arm}),
    el('td',{className:'num',textContent:`${r.figures} of ${r.n}`}),
    ...(redrawn?[el('td',{className:'num',textContent:fixed(r)})]:[]),
    ...(edited?[el('td',{className:'num',textContent:r.redraws||r.edits?`${r.edits} of ${r.figures}`:'—'})]:[]),
    el('td',{className:'num',textContent:r.replayed?`${r.figures+r.replayed} of ${r.n}`:'—'}),
    el('td',{className:'num',textContent:r.graded?`${r.clear} of ${r.graded}`:'not graded'}),
    el('td',{className:'num',textContent:r.glance.length?`${(r.glance.reduce((a,b)=>a+b,0)/r.glance.length).toFixed(1)} mean · ${r.glance.filter(s=>s===5).length} of ${r.glance.length} scored 5`:'not scored'}),
    bar(r,'seconds',r.seconds.toFixed(0)+' s'),bar(r,'output',fmt(r.output)),bar(r,'input',fmt(r.input)),bar(r,'code',fmt(r.code)),
    el('td',{className:'num',textContent:r.cost==null?'—':'$'+r.cost.toFixed(3)}))));
}

const pngOf=run=>data.history?'api/history/png?figure='+run.png:`api/ablation/png?study=${encodeURIComponent(data.study)}&run=${encodeURIComponent(run.run)}`;
const firstOf=run=>run.retryOf&&data.runs.find(r=>r.run===run.retryOf);

// The places to outline on one figure. A first draw shows what the machine check flagged, numbered.
// A redraw shows the same numbers where those labels are now: fixed, still flagged, or new.
function marksOf(run){
  const first=firstOf(run), out=[];
  if(run.outcome&&first?.marks){
    run.outcome.then.forEach((t,i)=>t.box&&out.push({box:t.box,tag:i+1,state:t.status,loose:t.how==='place'}));
    run.outcome.new.forEach(j=>run.marks[j].box&&out.push({box:run.marks[j].box,tag:'+',state:'new'}));
  }else (run.marks||[]).forEach((d,i)=>d.box&&out.push({box:d.box,tag:i+1,state:'flagged'}));
  return out;
}

// One figure, or the part of it inside VIEW ([x, y, width, height] in plate units), with its outlines.
// The outlines show only while the page has them switched on.
function shot(run,label,view,only){
  const tall=run.plateHeight||1, layer=el('div',{className:'marks'}), seen={};
  for(const m of marksOf(run).filter(m=>only==null||m.tag===only)){
    const [x0,y0,x1,y1]=m.box, px=5/1000, py=5/tall;
    const mark=el('div',{className:'mark '+m.state+(m.loose?' loose':'')+(y0*tall<26?' under':'')},el('b',{textContent:m.state==='fixed'?m.tag+' ✓':m.tag}));
    Object.assign(mark.style,{left:100*(x0-px)+'%',top:100*(y0-py)+'%',width:100*(x1-x0+2*px)+'%',height:100*(y1-y0+2*py)+'%'});
    // Two outlines that start at one corner keep their numbers side by side.
    const corner=Math.round(x0*60)+','+Math.round(y0*60), at=seen[corner]=(seen[corner]??-1)+1;
    mark.firstChild.style.marginLeft=at*26+'px';
    layer.append(mark);
  }
  const sheet=el('div',{className:'sheet'},el('img',{src:pngOf(run),loading:'lazy',alt:label}),layer);
  const box=el('div',{className:'shot'},sheet);
  if(view){
    const [x,y,w,h]=view;
    box.classList.add('crop');box.style.aspectRatio=w+'/'+h;
    Object.assign(sheet.style,{width:100000/w+'%',left:-100*x/w+'%',top:-100*y/h+'%'});
  }
  return box;
}

function enlarge(node,href){
  $('zoomShot').replaceChildren(node);$('zoomLink').href=href;$('zoom').showModal();
}

function figure(run,label){
  const button=el('button',{type:'button',ariaLabel:'Enlarge '+label},shot(run,label));
  button.onclick=()=>enlarge(shot(run,label),pngOf(run));
  return button;
}

// What the machine check says about one figure, in one line.
function checked(run){
  if(!run.marks)return null;
  const line=el('div',{className:'check'}), first=firstOf(run);
  if(run.outcome&&first?.marks){
    const fixed=run.outcome.then.filter(t=>t.status==='fixed').length, all=run.outcome.then.length, extra=run.outcome.new.length;
    // The check can change after a draw. A redraw then answers reports that today's check no longer makes.
    if(!all&&!extra&&run.reported?.length)line.append(`This redraw answered ${run.reported.length} report${run.reported.length===1?'':'s'} of the check as it was then. Today’s check flags nothing in the first draw.`);
    else line.append(el('span',{className:'tag '+(fixed===all&&!extra?'fixed':'left'),textContent:`${fixed} of ${all} fixed`}),
      [all-fixed?`${all-fixed} still flagged`:'',extra?`${extra} new`:''].filter(Boolean).join(' · ')||'nothing else flagged');
  }else if(run.marks.length){
    line.append(el('span',{className:'tag left',textContent:`${run.marks.length} flagged`}),'by the machine check');
  }else line.append('Machine check: nothing flagged');
  return line;
}

function cell(run,replay){
  const box=el('div',{className:'cell'}), grades=data.notes.grades||{};
  if(!run)return el('div',{className:'cell'},el('div',{className:data.notes.missingCell?'nofig calm':'nofig',textContent:data.notes.missingCell||'Not run'}));
  const label=`${MODELS[run.model]}, ${armName(run.arm)}, ${run.prompt}`;
  box.append(run.hasPng?figure(run,label):el('div',{className:'nofig',textContent:'No figure. '+why(run)}));
  const g=grades[run.run], meta=el('div',{className:'meta'});
  if(run.replayOf)meta.append('Renderer replay of the saved command in '+run.replayOf+'. The numbers below are from the original draw.',el('br'));
  if(g)meta.append(el('span',{className:'tag '+g.grade,textContent:GRADES[g.grade]}),g.note,el('br'));
  const look=data.glances[run.run];
  const check=checked(run);if(check)meta.append(check);
  // The draw turn keeps one figure: the redraw when the check finds it better, the first draw otherwise.
  const redo=data.runs.find(r=>r.retryOf===run.run&&r.kept!=null), kept=run.retryOf?run.kept:redo?!redo.kept:null;
  if(kept!=null)
    meta.append(el('div',{className:'check'},el('span',{className:'tag '+(kept?'fixed':'aside'),textContent:kept?'Kept':'Set aside'}),
      kept?'This is the figure the reader gets.':run.retryOf?(run.keptReason||'The first draw was kept.'):'The redraw replaced it.'));
  for(const reason of run.lostAttempts||[])meta.append(el('div',{className:'check'},el('span',{className:'tag left',textContent:'Asked twice'}),
    'The first answer gave no figure: '+reason.split('\n')[0]));
  if(look)meta.append(el('span',{className:'tag glance'+look.score,textContent:`Your glance: ${look.score} of 5`}),look.note?'“'+look.note+'”':'',el('br'));
  if(data.history)meta.append(run.totalMs?`${(run.totalMs/1000).toFixed(0)} s`+(run.tokens.output?` · ${fmt(run.tokens.output)} output tokens`:''):'');
  else meta.append(`${(run.totalMs/1000).toFixed(0)} s · ${fmt(run.tokens.output)} output tokens · ${fmt(run.codeChars)} code characters`+(run.costUsd!=null?` · $${run.costUsd.toFixed(3)}`:''),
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
  const ids=[...new Set(live.map(r=>r.prompt))];
  $('prompts').replaceChildren(...ids.map(id=>{
    const mine=live.filter(r=>r.prompt===id), first=mine[0];
    // A study can ask for the same columns in every row. A missing step then says why it is missing.
    const fixed=data.notes.fixedArms||[], arms=[...fixed,...armsOf(mine).filter(a=>!fixed.includes(a))];
    const section=el('article',{className:'prompt',id:first.run.split('--')[0]},el('h2',{textContent:[id,first.domain].filter(Boolean).join(' · ')}),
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
      section.append(grid,data.history?'':judge(id,mine));
      return section;
    }
    // One drawer and several tries of each way of redrawing: one figure for each different result.
    const every=[...arms], {shown,more}=models.length===1&&!everyTry?oneOfEach(arms,mine):{shown:arms,more:{}};
    const hidden=every.length-shown.length, redraws=every.filter(a=>mine.some(r=>r.arm===a&&r.retryOf)).length;
    arms.splice(0,arms.length,...shown);
    let tries='';
    if(hidden||everyTry&&models.length===1&&oneOfEach(every,mine).shown.length<every.length){
      const button=el('button',{type:'button',className:'link',textContent:everyTry?'Show one for each result':`Show all ${redraws} redraws`});
      button.onclick=()=>{
        const index=[...$('prompts').children].indexOf(section), top=section.getBoundingClientRect().top;
        everyTry=!everyTry;localStorage.setItem('autofig-tries',everyTry?'all':'one');prompts();
        scrollBy(0,$('prompts').children[index].getBoundingClientRect().top-top);
      };
      tries=el('p',{className:'fine tries'},everyTry?`All ${redraws} redraws are shown. `
        :`${redraws-hidden} of ${redraws} redraws are shown: for each way of redrawing, one for each different result of the machine check. The other ${hidden} got the same result as the one shown. `,button);
    }
    grid.style.setProperty('--arms',arms.length);
    // With many redraws the row scrolls sideways and the first draw stays in view beside them.
    const pinned=mine.find(r=>mine.some(q=>q.retryOf===r.run))?.arm;
    const pin=(node,arm)=>{if(arm===pinned)node.classList.add('pin');return node;};
    grid.append(el('span',{className:'side'}),...arms.map(a=>pin(el('span',{className:'head'},armName(a).toUpperCase(),
      more[a]?el('em',{textContent:`+${more[a]} more with the same result`}):''),a)));
    for(const model of models){
      grid.append(el('span',{className:'side',textContent:MODELS[model]}),...arms.map(arm=>{
        return pin(pair(mine.find(r=>r.model===model&&r.arm===arm)),arm);
      }));
    }
    const strip=models.length===1?places(arms,mine,pinned):'';
    const wide=el('div',{className:'scroller'+(arms.length>5?' many':'')},grid,strip);
    section.append(tries,wide,data.history?'':judge(id,mine));
    return section;
  }));
}

// For one prompt whose redraws answer a first draw: each flagged place, cut from the first draw and from every redraw.
function places(arms,mine,pinned){
  const col=arm=>mine.find(r=>r.arm===arm&&!r.replayOf)||mine.find(r=>r.arm===arm);
  const shown=arms.map(col).map(run=>run&&!run.hasPng?data.runs.find(r=>r.replayOf===run.run+'.json'&&r.hasPng)||run:run);
  const first=shown.find(run=>run?.marks&&shown.some(r=>r?.retryOf===run.run));
  if(!first||!first.marks.length)return '';
  const grid=el('div',{className:'grid places'});grid.style.setProperty('--arms',arms.length);
  const units=(run,box)=>[box[0]*1000,box[1]*run.plateHeight,(box[2]-box[0])*1000,(box[3]-box[1])*run.plateHeight];
  // One window size for a row, so that the first draw and the redraws are at the same magnification.
  const windows=entries=>{
    const sizes=entries.map(([run,box])=>units(run,box));
    let w=Math.min(1000,Math.max(300,...sizes.map(u=>u[2]+90))), h=Math.max(w*.24,...sizes.map(u=>u[3]+60));
    if(h>w*.8)w=Math.min(1000,h/.8);
    return entries.map(([run,box],i)=>{
      const [x,y,bw,bh]=sizes[i], tall=Math.min(h,run.plateHeight);
      return [Math.max(0,Math.min(1000-w,x+bw/2-w/2)),Math.max(0,Math.min(run.plateHeight-tall,y+bh/2-tall/2)),w,tall];
    });
  };
  const how={label:'',reworded:'Label rewritten',place:'Label removed; the same place is shown',defect:''};
  first.marks.forEach((defect,i)=>{
    const cells=shown.map(run=>{
      if(!run)return null;
      if(run===first)return {run,box:defect.box,note:defect.message};
      const then=run.retryOf===first.run&&run.outcome?.then[i];
      if(!then)return {run,text:run.hasPng?'':'No figure'};
      return {run,box:then.box,status:then.status,note:how[then.how]};
    });
    const cut=windows(cells.filter(c=>c?.box).map(c=>[c.run,c.box]));
    grid.append(el('span',{className:'side'},el('b',{className:'number',textContent:i+1})),...cells.map(c=>{
      const cell=el('div',{className:'place'+(c?.run===first?' pin':'')});
      if(!c)return cell;
      if(c.box)cell.append(shot(c.run,'Flagged place '+(i+1),cut.shift(),i+1));
      else if(c.run===first)cell.append(el('p',{className:'whole',textContent:'This finding is about the whole figure.'}));
      const line=el('p');
      if(c.status)line.append(el('span',{className:'tag '+c.status,textContent:c.status==='fixed'?'Fixed':'Still flagged'}));
      line.append(c.note||c.text||'');cell.append(line);
      return cell;
    }));
  });
  // What a redraw added that the first draw did not have.
  const added=shown.map(run=>run?.retryOf===first.run&&run.outcome?run.outcome.new.map(j=>run.marks[j]):[]);
  for(let k=0;k<Math.max(...added.map(a=>a.length));k++){
    grid.append(el('span',{className:'side'},el('b',{className:'number',textContent:'+'})),...shown.map((run,j)=>{
      const cell=el('div',{className:'place'+(run===first?' pin':'')}), defect=added[j][k];
      if(!defect)return cell;
      if(defect.box)cell.append(shot(run,'New flagged place',windows([[run,defect.box]])[0],'+'));
      cell.append(el('p',{},el('span',{className:'tag new',textContent:'New'}),defect.message));
      return cell;
    }));
  }
  const told=shown.find(run=>run?.retryOf===first.run&&run.reported?.length)?.reported;
  const one=!!data.notes.fixedArms;   // A draw turn has one redraw. A comparison study has several tries.
  return el('div',{className:'placesbox'},el('h3',{textContent:one?'Flagged places: first draw, then the redraw':'Flagged places: first draw, then each redraw'}),
    el('p',{className:'fine',textContent:(one?'':'Each redraw was made from the first draw alone; the redraws are separate tries, not rounds. ')+'A place is “fixed” when today’s machine check no longer flags the same labels. Whether it reads better is for you to judge.'}),
    grid,told?el('details',{},el('summary',{textContent:'The sentences the drawer got'}),el('ol',{},...told.map(t=>el('li',{textContent:t})))):'');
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

// Outlines of the flagged places: one switch for the page, kept between visits.
function outline(on){
  document.body.classList.toggle('outlined',on);localStorage.setItem('autofig-outlines',on?'on':'off');
  for(const button of document.querySelectorAll('.outline-switch')){button.setAttribute('aria-pressed',on);button.textContent=on?'Hide outlines':'Show outlines';}
}
for(const button of document.querySelectorAll('.outline-switch'))button.onclick=()=>outline(!document.body.classList.contains('outlined'));
outline(localStorage.getItem('autofig-outlines')!=='off');
addEventListener('keydown',event=>{
  if(event.key.toLowerCase()!=='o'||event.metaKey||event.ctrlKey||event.altKey||event.target.closest?.('input,textarea,select'))return;
  outline(!document.body.classList.contains('outlined'));
});
// A click on the enlarged picture, or beside it, closes it.
$('zoom').onclick=event=>{if(!event.target.closest('form'))$('zoom').close();};
$('study').onchange=()=>load($('study').value);
load(new URLSearchParams(location.search).get('study'));
