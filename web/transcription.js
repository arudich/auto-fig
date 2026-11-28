// Produces final passages and separate interim captions. The speech-end timestamp is a browser estimate.
export function microphone({onFinal,onInterim,onState,onError,onEnd}) {
  const Engine=window.SpeechRecognition||window.webkitSpeechRecognition;
  let recognizer, active=false, start, end;
  return {
    get active(){return active;},
    start(){
      if(!Engine)throw Error('Microphone transcription needs a browser with speech recognition, such as Chrome. Typed input is available here.');
      const rec=new Engine();recognizer=rec;
      let captured=false;
      rec.lang=navigator.language||'en-US';rec.interimResults=true;rec.continuous=true;
      rec.onaudiostart=()=>{captured=true;start=performance.now();end=null;};
      rec.onspeechstart=()=>{start=performance.now();end=null;};
      rec.onspeechend=()=>{end=performance.now();};
      rec.onresult=e=>{
        captured=true;
        let interim='';
        for(let i=e.resultIndex;i<e.results.length;i++){
          const text=e.results[i][0].transcript.trim();
          if(start==null && !e.results[i].isFinal)start=performance.now();
          if(e.results[i].isFinal && text){
            const now=performance.now();
            onFinal(text,{start:start??now,transcription:start!=null?now-start:null,endpointLatency:end!=null?Math.max(0,now-end):null});
            start=end=null;
          }else interim+=text+' ';
        }
        onInterim(interim);
      };
      rec.onerror=e=>{active=false;onError('Microphone: '+e.error.replaceAll('-',' '));onState(false);};
      rec.onend=()=>{
        if(rec!==recognizer)return;
        onInterim('');
        if(active&&captured){
          captured=false;
          try{rec.start();return;}catch(err){onError(err.message);}
        }else if(active)onError('Speech recognition ended before this view received microphone audio.');
        active=false;onState(false);onEnd?.();
      };
      rec.start();active=true;onState(true);
    },
    stop(){active=false;recognizer?.stop();onState(false);}
  };
}
