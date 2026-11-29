"""Exercise the ordinary review page with a deterministic failed stream and no-op."""
import json
import os
from http.server import ThreadingHTTPServer
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import threading
import unittest
from unittest.mock import patch

from app import Handler
from figures import render
import review_studio

BROWSER=next((p for n in ('chromium','google-chrome','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
              if (p:=shutil.which(n))),None)
PAGE="""<!doctype html><iframe id=f src="/review.html?room=graph-diffusion&v=initial"></iframe><script>
const frame=document.getElementById('f'),wait=ms=>new Promise(r=>setTimeout(r,ms));
async function until(fn){for(let i=0;i<220;i++){if(fn())return;await wait(50)}throw Error('Timeout: '+fn.toString()+' '+el('status')?.textContent+' '+el('attempt')?.textContent);}
const el=id=>frame.contentDocument?.getElementById(id);
async function send(text){
 const w=el('words');w.value=text;w.dispatchEvent(new Event('input'));el('revise').click();
 await until(()=>!el('revise').disabled && !el('attempt').hidden);
}
(async()=>{try{
 await until(()=>el('version')?.textContent.includes('Revision 1'));
 if(el('models').querySelector('[aria-pressed=true]').textContent!=='Sol'||
    el('reviewerChoices').querySelector('[aria-pressed=true]').textContent!=='Sol')throw Error('Sol is not the default');
 await send('The title should teach the method.');
 if(!el('attempt').textContent.includes('Fixture provider error')||!el('words').value)throw Error('Failure lost');
 await send('Revise as described');
 if(!el('attempt').textContent.includes('no visible change')) throw Error('No-change outcome missing');
 const previous=frame.contentDocument;frame.contentWindow.location.reload();
 await until(()=>frame.contentDocument!==previous);
 await until(()=>el('version')?.textContent.includes('Revision 1') && el('attempt')?.textContent.includes('no visible change'));
 if(!el('logbook').textContent.includes('Fixture provider error'))throw Error('Historic failure missing');
 await send('Retry the saved instructions');
 if(!el('attempt').textContent.includes('Partial revision saved'))throw Error('Lost valid prefix: '+el('attempt').textContent+' '+el('status')?.textContent);
 const partialPage=frame.contentDocument;frame.contentWindow.location.reload();
 await until(()=>frame.contentDocument!==partialPage);
 await until(()=>el('attempt')?.textContent.includes('Malformed trailing command'));
 if(el('words').value!=='Retry the saved instructions')throw Error('Partial revision lost retry draft');
 const revisionsBeforeStall=el('versions').querySelectorAll('button').length;
 const waiting=send('Stop this stalled drawing');
 await until(()=>el('status').textContent.includes('Sol is generating')&&!el('stopDraw').hidden);
 const grade=el('verdict').querySelector('button');
 if(grade.disabled||el('compare').disabled||el('expand').disabled)throw Error('Stalled drawing locked the room');
 grade.click();
 await until(()=>el('status').textContent.includes('Grade saved'));
 el('stopDraw').click();
 await waiting;
 if(!el('attempt').textContent.includes('Drawing stopped')||el('words').value!=='Stop this stalled drawing')
   throw Error('Stop did not preserve the request');
 const clock=frame.contentWindow;
 const realTimer=clock.setTimeout.bind(clock);
 clock.setTimeout=(fn,ms,...args)=>realTimer(fn,ms===60000?250:ms,...args);
 await send('Keep this timed-out request');
 if(!el('attempt').textContent.includes('No drawing progress')||el('stopDraw').hidden===false)
   throw Error('Timeout did not restore controls');
 el('words').value='';el('restoreRequest').click();
 if(el('words').value!=='Keep this timed-out request')throw Error('Could not reload saved request');
 const n=el('versions').querySelectorAll('button').length;
 if(n!==revisionsBeforeStall)throw Error('Stalled attempt created a revision');
 await send('Show the real layout regression');
 if(!el('attempt').textContent.includes('Label layout:')||el('versions').querySelectorAll('button').length!==n)
   throw Error('Overlapping panel replaced the saved figure');
 const w=el('words');w.value='Retry with a projection';w.dispatchEvent(new Event('input'));el('revise').click();
 await until(()=>el('versions').querySelectorAll('button').length===n+1&&!el('revise').disabled);
 if(!el('status').textContent.includes('saved'))throw Error('Projection revision was not saved');
 const check=el('titleCheck').querySelector('button');
 if(!check||check.disabled)throw Error('Headline check is unavailable on demand');
 el('words').value='Retry the saved instructions';el('words').dispatchEvent(new Event('input'));
 el('reviewerChoices').querySelectorAll('button')[1].click();
 if(el('models').querySelector('[aria-pressed=true]').textContent!=='Sol')throw Error('Reviewer changed drawer');
 el('suggest').click();
 await until(()=>el('designReview').querySelector('button') && !el('suggest').disabled);
 el('designReview').querySelector('button').click();
 if(!el('words').value.includes('Draw the missing connection.'))throw Error('Suggestion not in draft');
 el('note').click();
 await until(()=>!el('note').disabled && el('logbook').textContent.includes('Draw the missing connection.'));
 await fetch('/finished',{method:'POST',body:'ok'});
}catch(e){await fetch('/finished',{method:'POST',body:e.message})}})();
</script>"""


@unittest.skipUnless(BROWSER,'Chrome required for the review-room integration check')
class RetryBrowserTests(unittest.TestCase):
    def test_error_and_no_change_remain_visible_across_reload(self):
        payloads=[];headline_checks=[];finished=threading.Event();outcome=[];release_stalls=threading.Event()
        archive=Path(__file__).resolve().parents[1]/'evaluation/human/reader-rooms/projection-qr-71d7e0fe12.json'
        rejected=next(r for r in json.loads(archive.read_bytes())['revisions']
                      if r['sha']=='4d2995bfb8f3b4e811ac69584d762eb6d184e008175e47b25c2ffa8ca0b30e0b')
        class Fixture(Handler):
            def log_message(self,*args):pass
            def do_GET(self):
                if self.path=='/fixture':
                    self.send_response(200);self.send_header('Content-Type','text/html');self.end_headers();self.wfile.write(PAGE.encode());return
                return super().do_GET()
            def do_POST(self):
                if self.path=='/finished':
                    outcome.append(self.rfile.read(int(self.headers['Content-Length'])).decode())
                    self.send_response(204);self.end_headers();finished.set();return
                if self.path=='/api/reviews/check-title':
                    headline_checks.append(self.rfile.read(int(self.headers['Content-Length'])))
                    self.send_response(200);self.end_headers();self.wfile.write(b'{}');return
                if self.path=='/api/turn':
                    payloads.append(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
                    data=([dict(type='error',message='Fixture provider error')] if len(payloads)==1 else
                          [dict(type='command',command=dict(op='noop')),dict(type='done')])
                    if len(payloads)==3:
                        panel=dict(payloads[-1]['scene'][0],headline='A New Lesson')
                        data=[dict(type='command',command=panel),dict(type='error',message='Malformed trailing command')]
                    if len(payloads)==6:
                        panel=rejected['scene'][0]
                        data=[dict(type='command',command=panel,svg=render(panel)),dict(type='done')]
                    if len(payloads)==7:
                        panel=dict(op='panel',id='test-projection',kind='projection',title='Projection',
                                   cases=[dict(label='Vector',axis=[1,0],vector=[1,1])])
                        data=[dict(type='command',command=panel,svg=render(panel)),dict(type='done')]
                    self.send_response(200);self.send_header('Content-Type','application/x-ndjson');self.end_headers()
                    if len(payloads) in (4,5):
                        self.wfile.write(b'{"type":"modelText"}\n');self.wfile.flush()
                        release_stalls.wait(20)
                        return
                    self.wfile.write(('\n'.join(map(json.dumps,data))+'\n').encode());return
                return super().do_POST()
        with TemporaryDirectory() as tmp,patch.dict(os.environ,{'AUTOFIG_REVIEW_DB':str(Path(tmp)/'review.db')}),patch('project_exports.sync_reviews'),patch('visual_review.review',return_value=dict(
                decision='revise',trace='Two states',observation='A missing link',instruction='Draw the missing connection.',preserve='The graph.')) as review:
            with ThreadingHTTPServer(('127.0.0.1',0),Fixture) as server:
                thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
                proc=subprocess.Popen([BROWSER,'--headless','--disable-gpu','--no-first-run','--use-mock-keychain',
                       '--disable-extensions','--disable-background-networking','--user-data-dir='+tmp+'/profile',
                       'http://127.0.0.1:'+str(server.server_port)+'/fixture'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                try:
                    self.assertTrue(finished.wait(40),'Browser did not finish')
                    self.assertEqual(outcome,['ok'])
                    self.assertEqual({payload['model'] for payload in payloads},{'gpt-6.2-sol'})
                    self.assertEqual(review.call_count,1)
                    self.assertTrue(review.call_args.kwargs['structured'])
                    self.assertEqual(headline_checks,[])
                    self.assertIn('Earlier revision request: The title should teach the method.',payloads[1]['recent'])
                    room=review_studio.get('graph-diffusion')
                    terminal=[json.loads(e['value'])['state'] for e in room['machineEvents'] if e['kind']=='machine-draw-end']
                    self.assertEqual(terminal,['failed','no-change','partial','failed','failed','failed','saved'])
                    self.assertTrue(any(line.startswith('Previous local layout check: Label layout:') for line in payloads[6]['recent']))
                    suggestion=next(json.loads(e['value']) for e in room['machineEvents'] if e['kind']=='machine-design-end')
                    self.assertEqual(suggestion['model'],'gpt-6.2-sol')
                    used=next(json.loads(e['value']) for e in room['machineEvents'] if e['kind']=='machine-suggestion-used')
                    self.assertEqual(used['readerText'],'Retry the saved instructions')
                finally:
                    release_stalls.set()
                    proc.terminate()
                    try:proc.wait(timeout=4)
                    except subprocess.TimeoutExpired:proc.kill();proc.wait()
                    server.shutdown();thread.join()
