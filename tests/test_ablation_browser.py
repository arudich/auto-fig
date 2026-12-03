"""The study page shows every arm a study drew, including one it has no built-in name for."""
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
PAGE="""<!doctype html><meta charset=utf-8><iframe id=f src="/ablation.html?study=pilot" width=1200 height=900></iframe><script>
const frame=document.getElementById('f'),wait=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{try{
 let doc;
 for(let i=0;i<200;i++){doc=frame.contentDocument;if(doc?.querySelectorAll('.prompt .cell img').length)break;await wait(50);}
 const heads=[...doc.querySelectorAll('.prompt .head')].map(n=>n.textContent);
 const summary=[...doc.querySelectorAll('#summary tr')].map(n=>n.textContent).join('|');
 await fetch('/finished',{method:'POST',body:JSON.stringify({figures:doc.querySelectorAll('.prompt .cell img').length,heads,summary})});
}catch(e){await fetch('/finished',{method:'POST',body:JSON.stringify({error:e.message})})}})();
</script>"""


@unittest.skipUnless(BROWSER,browser_unavailable())
class AblationBrowserTests(unittest.TestCase):
    def test_an_arm_without_a_built_in_name_is_shown_beside_the_others(self):
        # The reader: "I only see one of each figure". The page dropped the arm drawn with the proposed rule.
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
            (store/'pilot'/'notes.json').write_text(json.dumps(dict(armLabels={'equation-rule':'With the equation rule'})))
            for arm in ('studio','equation-rule','before-rules'):
                name='heap--'+arm+'--sol'
                (store/'pilot'/'runs'/(name+'.json')).write_text(json.dumps(dict(prompt='heap',passage='Delete the root of a heap.',arm=arm,model='gpt-6.2-sol',
                    commands=[{'op':'panel','kind':'vector','program':''}],rejected=[],totalMs=1000,usage={'output_tokens':10})))
                (store/'pilot'/'figures'/(name+'.png')).write_bytes(PNG)
            with patch.object(library_ablation,'STORE',store),ThreadingHTTPServer(('127.0.0.1',0),Fixture) as server:
                thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
                proc=subprocess.Popen([BROWSER,'--headless','--disable-gpu','--no-first-run','--use-mock-keychain',
                       '--disable-extensions','--disable-background-networking','--user-data-dir='+tmp+'/profile',
                       'http://127.0.0.1:'+str(server.server_port)+'/fixture'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                try:
                    self.assertTrue(finished.wait(40),'Browser did not finish')
                    found=json.loads(outcome[0])
                    self.assertEqual(found.get('figures'),3,found)
                    self.assertEqual(found['heads'][1:],['BEFORE-RULES','WITH THE EQUATION RULE'])
                    self.assertIn('With the equation rule',found['summary'])
                finally:
                    proc.terminate()
                    try:proc.wait(timeout=4)
                    except subprocess.TimeoutExpired:proc.kill();proc.wait()
                    server.shutdown();thread.join()


if __name__=='__main__':
    unittest.main()
