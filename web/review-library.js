import {repository} from './store.js';
import {Plate} from './plates.js';
import {snapshotPng} from './review-image.js';
import {saveExport} from './project-exports.js';

async function oldConversations(){
  const db=await new Promise((resolve,reject)=>{
    const request=indexedDB.open('autofig-comparisons');
    request.onupgradeneeded=()=>request.transaction.abort();
    request.onsuccess=()=>resolve(request.result);
    request.onerror=()=>{
      if(request.error.name==='AbortError')resolve(null);
      else reject(request.error);
    };
  });
  if(!db)return [];
  try{
    return await new Promise((resolve,reject)=>{
      const request=db.transaction('conversations').objectStore('conversations').getAll();
      request.onsuccess=()=>resolve(request.result);
      request.onerror=()=>reject(request.error);
    });
  }finally{db.close();}
}

export function setupLibrary({$,make,api,roomUrl}){
  function button(label,action){
    const control=make('button',label,'secondary');control.type='button';control.onclick=action;
    return control;
  }
  function loadOnOpen(id,load,onError){
    const section=$(id);
    async function loadSection(){
      if(!section.open)return;
      section.ontoggle=null;
      try{await load();}
      catch(error){onError(error.message);section.ontoggle=loadSection;}
    }
    section.ontoggle=loadSection;
  }
  function filtered(items,filter,list,item){
    const field=$(filter),box=$(list),query=field.value.trim().toLowerCase();
    const matches=items.filter(row=>[row.title,row.group].some(s=>s?.toLowerCase().includes(query)));
    box.replaceChildren(...matches.map(item));
    if(!matches.length)box.textContent='No matches.';
  }
  loadOnOpen('savedReviews',async()=>{
    const [rooms,chains]=await Promise.all(['reviews','reviews/catalog'].map(async path=>(await api(path)).json()));
    const all=[...new Map([...chains,...rooms].map(row=>[row.id,row])).values()];
    const update=()=>filtered(all,'roomFilter','rooms',row=>{
      const link=make('a',row.title);link.href=roomUrl(row.id);return link;
    });
    $('roomFilter').oninput=update;update();
  },message=>{$('rooms').textContent=message;});

  loadOnOpen('promptLibrary',async()=>{
    const prompts=await (await api('prompts')).json();
    const transcripts=repository.read().runs.filter(r=>!r.fixture&&r.entries.length).map(r=>({
      title:r.title,group:'Transcript',passages:r.entries.map(e=>e.text)
    }));
    function loadPrompt(text){
      const field=$('newPrompt');
      if(field.readOnly)return;
      field.value=text;field.dispatchEvent(new Event('input'));field.focus();
    }
    const update=()=>filtered([...transcripts,...prompts],'promptFilter','prompts',row=>{
      const label=[row.group,row.title].filter(Boolean).join(' · ');
      if(row.passages.length===1)return button(label,()=>loadPrompt(row.passages[0]));
      const items=make('details');
      items.append(make('summary',label));
      row.passages.forEach((text,i)=>items.append(button((i+1)+'. '+text.slice(0,84),()=>loadPrompt(text))));
      return items;
    });
    $('promptFilter').oninput=update;update();
  },message=>{$('prompts').textContent=message;});

  loadOnOpen('archivedConversations',async()=>{
    const archive=$('archive'),conversations=await oldConversations();
    const runs=repository.read().runs.filter(r=>!r.fixture&&r.entries.length);
    async function action(control,task){
      control.disabled=true;$('archiveStatus').textContent='';
      try{$('archiveStatus').textContent=await task();}
      catch(error){$('archiveStatus').textContent=error.message;}
      finally{control.disabled=false;}
    }
    function exportButton(title,kind,payload){
      return button('Export '+title,event=>action(event.currentTarget,()=>saveExport({kind,title,payload})));
    }
    for(const conversation of conversations){
      const section=make('details'),actions=make('div','','actions');
      actions.append(exportButton(conversation.title,'comparison',{
        schema:'autofig.comparison.v1',exportedAt:new Date().toISOString(),conversation
      }));
      section.append(make('summary',conversation.title),actions);
      for(const {model,turns} of conversation.branches){
        const saved=turns.map((turn,i)=>({turn,i})).filter(({turn})=>turn.sceneAfter?.length&&['complete','partial'].includes(turn.state));
        if(!saved.length)continue;
        const revisions=make('div','','library-list');
        for(const {turn,i} of saved){
          revisions.append(button('Review '+model+' · Turn '+(i+1),event=>action(event.currentTarget,async()=>{
            const plate=new Plate(document.createElementNS('http://www.w3.org/2000/svg','svg'));
            await plate.restore(new Map(turn.sceneAfter.map(p=>[p.id,p])),conversation.title);
            await api('reviews/create',{room:turn.id,title:conversation.title,
              prompt:turns.slice(0,i+1).map(t=>t.input).join('\n\n').slice(-48000),originalObjective:turns[0].input,
              model,scene:turn.sceneAfter,png:await snapshotPng(plate)});
            location.assign(roomUrl(turn.id));
            return 'Review opened.';
          })));
        }
        section.append(revisions);
      }
      archive.append(section);
    }
    for(const run of runs){
      const row=make('div','','actions');
      row.append(exportButton(run.title,'run',{version:1,run}));
      archive.append(row);
    }
    if(!archive.childElementCount)archive.textContent='No older work is stored in this browser at this address.';
  },message=>{$('archiveStatus').textContent=message;});
}
