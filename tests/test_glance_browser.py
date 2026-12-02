"""Exercise the glance page: magnify a figure, dictate a note, and keep dictation on for the next figure."""
import base64
import json
from http.server import ThreadingHTTPServer
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import threading
import unittest
from unittest.mock import patch

from app import Handler
from browser_runtime import browser_executable, browser_unavailable
import library_ablation

BROWSER=browser_executable()
PNG=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==')
PAGE="""<!doctype html><iframe id=f src="/glance.html?study=pilot" width=1200 height=900></iframe><script>
const frame=document.getElementById('f'),wait=ms=>new Promise(r=>setTimeout(r,ms));
const el=id=>frame.contentDocument?.getElementById(id),win=()=>frame.contentWindow;
async function until(fn){for(let i=0;i<200;i++){if(fn())return;await wait(50)}throw Error('Timeout: '+fn.toString()+' '+el('status')?.textContent);}
const key=k=>win().dispatchEvent(new (win().KeyboardEvent)('keydown',{key:k,bubbles:true,cancelable:true}));
const picked=()=>frame.contentDocument.querySelectorAll('.picked').length;
(async()=>{try{
 await until(()=>el('count')?.textContent.includes('2 figures'));
 // A speech engine like the browser's: each start hears one phrase.
 let starts=0;
 win().SpeechRecognition=class{
   start(){const n=++starts;setTimeout(()=>{this.onaudiostart?.();
     this.onresult?.({resultIndex:0,results:[Object.assign([{transcript:'spoken note '+n}],{isFinal:true})]});},50);}
   stop(){setTimeout(()=>this.onend?.(),10);}};
 el('start').click();
 await until(()=>!el('answer').hidden);
 if(!el('magnified').hidden)throw Error('Magnified view opened by itself');
 el('shot').click();
 await until(()=>!el('magnified').hidden);
 if(!el('magshot').src.includes('api/ablation/png'))throw Error('Magnified view has no figure');
 const width=el('magshot').style.width;key('+');
 if(el('magshot').style.width===width)throw Error('Plus did not enlarge the figure');
 key('4');key('Enter');
 if(picked()||!el('progress').textContent.startsWith('1 of 2'))throw Error('Keys scored the figure while it was magnified');
 key('Escape');
 if(!el('magnified').hidden)throw Error('Escape did not close the magnified view');
 key('z');
 if(el('magnified').hidden)throw Error('Z did not magnify');
 el('magclose').click();
 el('dictate').click();
 await until(()=>el('note').value==='spoken note 1');
 if(el('dictate').getAttribute('aria-pressed')!=='true')throw Error('Dictation is not shown as on');
 key('4');key('Enter');
 await until(()=>el('progress').textContent.startsWith('2 of 2')&&!el('answer').hidden);
 await until(()=>starts===2&&el('note').value==='spoken note 2');
 el('dictate').click();
 await until(()=>el('dictate').getAttribute('aria-pressed')==='false');
 key('5');key('Enter');
 await until(()=>!el('done').hidden);
 await fetch('/finished',{method:'POST',body:'ok'});
}catch(e){await fetch('/finished',{method:'POST',body:e.message})}})();
</script>"""


@unittest.skipUnless(BROWSER,browser_unavailable())
class GlanceBrowserTests(unittest.TestCase):
    def test_reader_magnifies_a_figure_and_dictates_notes_across_figures(self):
        finished=threading.Event();outcome=[]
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
                return super().do_POST()
        with TemporaryDirectory() as tmp:
            store=Path(tmp)/'store'
            for folder in ('runs','figures'):
                (store/'pilot'/folder).mkdir(parents=True)
            for name in ('heap--studio--claude','heap--studio--sol'):
                (store/'pilot'/'runs'/(name+'.json')).write_text(json.dumps(dict(prompt='heap',arm='studio',commands=[{'op':'panel'}])))
                (store/'pilot'/'figures'/(name+'.png')).write_bytes(PNG)
            with patch.object(library_ablation,'STORE',store),ThreadingHTTPServer(('127.0.0.1',0),Fixture) as server:
                thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
                proc=subprocess.Popen([BROWSER,'--headless','--disable-gpu','--no-first-run','--use-mock-keychain',
                       '--disable-extensions','--disable-background-networking','--user-data-dir='+tmp+'/profile',
                       'http://127.0.0.1:'+str(server.server_port)+'/fixture'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                try:
                    self.assertTrue(finished.wait(40),'Browser did not finish')
                    self.assertEqual(outcome,['ok'])
                    saved=[json.loads(line) for line in (store/'pilot'/'glances.jsonl').read_text().splitlines()]
                    self.assertEqual([(entry['score'],entry['note']) for entry in saved],[(4,'spoken note 1'),(5,'spoken note 2')])
                finally:
                    proc.terminate()
                    try:proc.wait(timeout=4)
                    except subprocess.TimeoutExpired:proc.kill();proc.wait()
                    server.shutdown();thread.join()


if __name__=='__main__':
    unittest.main()
