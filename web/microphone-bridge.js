import {microphone} from './transcription.js';
const key=location.hash.slice(1),button=document.querySelector('#toggle'),message=document.querySelector('#message');
const snapshot={key,text:'',interim:'',error:'',state:'waiting'};
let writing=false,dirty=false,closed=false;
async function publish(){
  if(closed)return;
  dirty=true;
  if(writing)return;
  writing=true;
  try{
    while(dirty){
      dirty=false;
      const res=await fetch('/api/microphone/write',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(snapshot)});
      if(!res.ok)throw Error('Editor dictation closed.');
    }
  }catch(err){closed=true;if(mic.active)mic.stop();button.disabled=true;message.textContent=err.message;}
  finally{writing=false;}
}
const mic=microphone({
  onFinal(text){snapshot.text=(snapshot.text+' '+text).trim().slice(0,12000);snapshot.interim='';publish();},
  onInterim(text){snapshot.interim=text.trim().slice(0,12000);publish();},
  onState(on){if(on){snapshot.state='listening';button.textContent='Stop dictation';message.textContent='Listening for your editor draft…';publish();}},
  onError(error){snapshot.error=error;message.textContent=error;},
  onEnd(){snapshot.state='ended';button.disabled=true;if(!snapshot.error&&!closed)message.textContent='Dictation finished.';publish();}
});
button.onclick=()=>{try{if(mic.active)mic.stop();else mic.start();}catch(err){snapshot.error=err.message;message.textContent=err.message;snapshot.state='ended';publish();}};
const heartbeat=setInterval(()=>{if(closed||snapshot.state==='ended')clearInterval(heartbeat);else publish();},1000);
window.addEventListener('pagehide',()=>{snapshot.state='ended';navigator.sendBeacon('/api/microphone/write',new Blob([JSON.stringify(snapshot)],{type:'application/json'}));});
