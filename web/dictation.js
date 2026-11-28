import {microphone} from './transcription.js';
import {icon} from './icons.js';

export function dictationControls(make,api,status){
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
  return {addMicrophone,finishDictation};
}
