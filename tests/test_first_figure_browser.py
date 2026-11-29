"""Verify that the normal Studio and comparison paths keep an accepted first figure."""
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import threading
import unittest

from app import Handler
from figures import DRAW, render, unpack_computed_data


BROWSER = next((p for n in ('chromium', 'google-chrome',
                            '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
                if (p := shutil.which(n))), None)
PAGE = """<!doctype html><iframe id="view"></iframe><script type="module">
import {apply} from '/scene.js';
const view = document.getElementById('view');
const get = id=>view.contentDocument?.getElementById(id);
const wait = ms=>new Promise(r=>setTimeout(r,ms));
async function until(fn){for(let i=0;i<180;i++){if(fn())return;await wait(50)}throw Error(fn.toString());}
try {
  for(const kind of __KINDS__) if(!apply(new Map(),{op:'panel',kind,id:'p'})) throw Error(kind);
  localStorage.setItem('autofig.welcome','1');
  view.src='/';
  await until(()=>get('activity')?.textContent==='Recorded example'||get('activity')?.textContent==='Ready for input');
  get('input').value='First figure in the studio';
  get('form').requestSubmit();
  await until(()=>get('activity')?.textContent==='Figure kept · Response incomplete');
  if(!get('sheet').querySelector('image')||!get('entries').textContent.includes('Fixture stream failed'))
    throw Error('Studio lost the accepted figure or its warning');
  view.src='/compare.html';
  await until(()=>get('lanes')?.querySelector('.lane'));
  get('common').value='First figure in the comparison';
  get('shared').requestSubmit();
  await until(()=>get('lanes')?.textContent.includes('Figure kept · Response incomplete'));
  if(!get('lanes').querySelector('.art image')||!get('lanes').textContent.includes('View figure'))
    throw Error('Comparison lost the partial figure or its history controls');
  const previous=view.contentDocument;
  view.contentWindow.location.reload();
  await until(()=>view.contentDocument!==previous && get('lanes')?.querySelector('.art image'));
  if(!get('lanes').textContent.includes('Fixture stream failed'))throw Error('Lost the warning after reload');
  await fetch('/finished',{method:'POST',body:'ok'});
}catch(err){await fetch('/finished',{method:'POST',body:err.message});}
</script>"""


@unittest.skipUnless(BROWSER, 'Chrome required for the first-figure integration check')
class FirstFigureBrowserTests(unittest.TestCase):
    def test_renderer_supported_panel_survives_a_failed_tail_in_both_workspaces(self):
        done = threading.Event()
        outcome = []
        requests = []
        panel = unpack_computed_data(dict(op='panel', id='transfer', kind='state-rows',
                     headline='Track a Shared Value', title='Two Steps',
                     columns=['Left','Right'], rows=[['Before',[6,4]], ['After',[4,6],1]]))
        events = [dict(type='command', command=panel, svg=render(panel)),
                  dict(type='error', message='Fixture stream failed')]

        class Fixture(Handler):
            def log_message(self, *_):
                pass

            def do_GET(self):
                if self.path == '/api/status':
                    return self.reply(dict(name='Auto Fig', connected=True, defaultModel='gpt-6.2-sol'))
                if self.path == '/fixture':
                    self.send_response(200)
                    self.send_header('Content-Type','text/html; charset=utf-8')
                    self.end_headers()
                    self.wfile.write(PAGE.replace('__KINDS__',json.dumps(sorted(DRAW))).encode())
                    return
                return super().do_GET()

            def do_POST(self):
                if self.path == '/finished':
                    outcome.append(self.rfile.read(int(self.headers['Content-Length'])).decode())
                    self.send_response(204)
                    self.end_headers()
                    done.set()
                    return
                if self.path == '/api/turn':
                    requests.append(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
                    self.send_response(200)
                    self.send_header('Content-Type','application/x-ndjson')
                    self.end_headers()
                    self.wfile.write(('\n'.join(map(json.dumps,events))+'\n').encode())
                    return
                return super().do_POST()

        with TemporaryDirectory() as temp, ThreadingHTTPServer(('127.0.0.1',0),Fixture) as server:
            thread = threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            proc = subprocess.Popen([BROWSER,'--headless','--disable-gpu','--no-first-run','--use-mock-keychain',
                '--disable-background-networking','--user-data-dir='+str(Path(temp)/'chrome'),
                f'http://127.0.0.1:{server.server_port}/fixture'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            try:
                self.assertTrue(done.wait(32), 'The browser fixture did not finish.')
                self.assertEqual(outcome,['ok'])
                self.assertEqual([r['provider'] for r in requests], ['direct','direct'])
                self.assertEqual(requests[1]['model'],'gpt-6.2-sol')
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=4)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
                server.shutdown()
                thread.join()
