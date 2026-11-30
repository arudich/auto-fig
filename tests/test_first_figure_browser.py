"""Verify the Review Studio landing page and its streamed first figure."""
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import threading
import unittest
from unittest.mock import patch

from app import Handler, ROOT
from browser_runtime import browser_executable, browser_unavailable
from figures import DRAW, render, unpack_computed_data
import review_studio


BROWSER = browser_executable()
PAGE = """<!doctype html><iframe id="view"></iframe><script type="module">
import {apply} from '/scene.js';
import {measureLabels} from '/label-check.js';
const view = document.getElementById('view');
const get = id=>view.contentDocument?.getElementById(id);
const wait = ms=>new Promise(r=>setTimeout(r,ms));
async function until(fn){for(let i=0;i<180;i++){if(fn())return;await wait(50)}throw Error(fn.toString());}
try {
  for(const kind of __KINDS__) if(!apply(new Map(),{op:'panel',kind,id:'p'})) throw Error(kind);
  const matrix=SVGSVGElement.prototype.getScreenCTM;
  SVGSVGElement.prototype.getScreenCTM=function(){
    return matrix.call(this.ownerSVGElement||this);
  };
  try {
    const art=`<svg xmlns="http://www.w3.org/2000/svg" width="500" height="400">
      <svg x="50" y="150" width="200" height="100" viewBox="0 0 400 200">
        <g role="img" aria-label="Equation"><rect x="20" y="120" width="100" height="12"/></g>
        <text x="20" y="220">Actually outside</text>
      </svg>
    </svg>`;
    const [audit]=measureLabels([[{kind:'composition',id:'test'},art]]);
    if(JSON.stringify(audit.clipped)!==JSON.stringify(['Actually outside']))
      throw Error('An inner SVG failed its viewport check: '+JSON.stringify(audit));
  } finally {
    SVGSVGElement.prototype.getScreenCTM=matrix;
  }
  localStorage.setItem('autofig.workspace.v1',JSON.stringify({runs:[{id:'saved',title:'Saved transcript',
    entries:[{text:'First passage'},{text:'Use only this saved passage'}]}]}));
  await new Promise((resolve,reject)=>{
    const request=indexedDB.open('autofig-comparisons',1);
    request.onupgradeneeded=()=>request.result.createObjectStore('conversations',{keyPath:'id'});
    request.onerror=()=>reject(request.error);
    request.onsuccess=()=>{
      const db=request.result,tx=db.transaction('conversations','readwrite');
      tx.objectStore('conversations').put({id:'prior',title:'Previous conversation',branches:[
        {model:'gpt-6-luna',turns:[{id:'old-turn',input:'Previous prompt',state:'complete',sceneAfter:[__PANEL__]}]}
      ]});
      tx.oncomplete=()=>{db.close();resolve();};
      tx.onabort=()=>reject(tx.error);
    };
  });
  for(const route of ['/', '/index.html','/compare.html','/refinements.html','/feedback.html']){
    const response=await fetch(route);
    if(!response.redirected||!response.url.endsWith('/review.html'))throw Error('Old route active: '+route);
  }
  const deep=await fetch('/compare.html?room=graph-diffusion&v=initial');
  if(!deep.url.endsWith('/review.html?room=graph-diffusion&v=initial'))throw Error('Lost deep link');
  for(const path of ['/review.html','/review.js','/label-check.js','/review.css']){
    const asset=await fetch(path);
    if(asset.headers.get('Cache-Control')!=='no-cache')throw Error('Browser can reuse an old asset: '+path);
  }
  view.src='/review.html?broken-module=1';
  await until(()=>get('reloadStudio')&&!get('reloadStudio').hidden);
  if(!get('studioStartupMessage').textContent.includes('could not start')||!get('drawFirst').disabled)
    throw Error('A missing module did not show a startup recovery action');
  view.src='/';
  await until(()=>get('studioStartup')?.hidden&&get('drawFirst')?.disabled===false);
  get('newFigure').open=true;get('promptLibrary').open=true;
  await until(()=>get('prompts').querySelector('button'));
  const filter=get('promptFilter');
  for(const text of ['Research','Saved transcript']){
    filter.value=text;filter.dispatchEvent(new Event('input'));
    if(!get('prompts').textContent.includes(text))throw Error('Missing prompt source '+text);
  }
  get('prompts').querySelectorAll('button')[1].click();
  if(get('newPrompt').value!=='Use only this saved passage')throw Error('Did not load one transcript item');
  get('startFigure').requestSubmit();
  await until(()=>!get('retryFirst').hidden&&!get('retryFirst').disabled&&get('newStatus').textContent.includes('runs outside'));
  if(!get('firstLive').hidden)throw Error('The unreadable panel was displayed');
  const failed=view.contentDocument;
  view.contentWindow.location.reload();
  await until(()=>view.contentDocument!==failed&&get('newFigure').open&&!get('retryFirst').hidden&&!get('retryFirst').disabled);
  if(get('newPrompt').value!=='Use only this saved passage')throw Error('Lost first-draw prompt');
  get('retryFirst').click();
  await until(()=>!get('firstLive').hidden&&get('firstLive').querySelector('image'));
  if(!get('drawFirst').textContent.includes('Drawing')||get('stopFirst').hidden)
    throw Error('Drawing progress or stop control missing');
  if(get('firstLive').querySelector('title')||get('firstLive').closest('[title]'))throw Error('Live figure has a native hover title');
  await fetch('/continue',{method:'POST'});
  await until(()=>get('attempt')?.textContent.includes('runs outside')&&get('figure').naturalWidth>0);
  if(get('figure').closest('[title]'))throw Error('Figure has a native hover title');
  const previous=view.contentDocument;
  view.contentWindow.location.reload();
  await until(()=>view.contentDocument!==previous && get('attempt')?.textContent.includes('runs outside'));
  get('figure').click();
  if(!get('zoom').open)throw Error('Figure did not expand');
  get('zoomImage').click();
  if(get('zoom').open)throw Error('Figure did not close');
  if(get('repairPartial').hidden)throw Error('Partial figure has no layout repair action');
  get('repairPartial').click();
  await until(()=>get('version').textContent.includes('Revision 2')&&get('attempt').hidden);
  get('savedReviews').open=true;
  await until(()=>get('rooms').textContent.includes('Track a Shared Value'));
  get('archivedConversations').open=true;
  await until(()=>get('archive').textContent.includes('Export Saved transcript'));
  const old=get('archive').querySelector('details');
  old.open=true;old.querySelector('.library-list button').click();
  await until(()=>get('version')?.textContent.includes('Luna')&&get('logbook').textContent.includes('Previous prompt'));
  await fetch('/finished',{method:'POST',body:'ok'});
}catch(err){await fetch('/finished',{method:'POST',body:err.message});}
</script>"""


@unittest.skipUnless(BROWSER, browser_unavailable())
class FirstFigureBrowserTests(unittest.TestCase):
    def test_first_drawing_and_partial_figure_can_recover_from_layout_failures(self):
        done = threading.Event()
        finish_stream = threading.Event()
        outcome = []
        requests = []
        panel = unpack_computed_data(dict(op='panel', id='transfer', kind='state-rows',
                     headline='Track a Shared Value', title='Two Steps',
                     columns=['Left','Right'], rows=[['Before',[6,4]], ['After',[4,6],1]]))
        rejected=dict(op='panel',id='comparison',kind='vector',title='Compare the Results',height=200,
                      fitLabels=False,program="fig.text(w-12,62,'Without Adjustment · M = I',19,'#112233','start');")
        rejected_event=dict(type='command',command=rejected,svg=render(rejected))
        good_event=dict(type='command',command=panel,svg=render(panel))
        fixed=dict(rejected,fitLabels=True)
        fixed_event=dict(type='command',command=fixed,svg=render(fixed))
        complete=dict(type='done')

        class Fixture(Handler):
            def log_message(self, *_):
                pass

            def do_GET(self):
                if self.path == '/api/status':
                    return self.reply(dict(name='Auto Fig', connected=True, defaultModel='gpt-6.2-sol'))
                if self.path == '/review.html?broken-module=1':
                    self.send_response(200)
                    self.send_header('Content-Type','text/html; charset=utf-8')
                    self.end_headers()
                    html=(ROOT/'web'/'review.html').read_text().replace("import('./review.js?", "import('./missing.js?")
                    self.wfile.write(html.encode())
                    return
                if self.path == '/fixture':
                    self.send_response(200)
                    self.send_header('Content-Type','text/html; charset=utf-8')
                    self.end_headers()
                    html=PAGE.replace('__KINDS__',json.dumps(sorted(DRAW))).replace('__PANEL__',json.dumps(panel))
                    self.wfile.write(html.encode())
                    return
                return super().do_GET()

            def do_POST(self):
                if self.path == '/continue':
                    finish_stream.set()
                    self.send_response(204)
                    self.end_headers()
                    return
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
                    if len(requests)==1:
                        events=[rejected_event]
                    elif len(requests)==2:
                        self.wfile.write(('\n'.join(map(json.dumps,[rejected_event,good_event]))+'\n').encode())
                        self.wfile.flush()
                        finish_stream.wait(12)
                        events=[]
                    else:
                        events=[dict(type='rejected',command=rejected,message='Invalid command'),fixed_event]
                    self.wfile.write(('\n'.join(map(json.dumps,[*events,complete]))+'\n').encode())
                    return
                if self.path=='/api/reviews/create' and len(requests)==2:
                    payload=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                    review_studio.post('create',payload)
                    return self.reply({'error':'Lost the acknowledgement after committing'},503)
                return super().do_POST()

        with TemporaryDirectory() as temp, ThreadingHTTPServer(('127.0.0.1',0),Fixture) as server:
            environment=patch.dict(os.environ,{'AUTOFIG_REVIEW_DB':str(Path(temp)/'reviews.sqlite')})
            sync=patch('project_exports.sync_reviews')
            environment.start();sync.start()
            self.addCleanup(environment.stop);self.addCleanup(sync.stop)
            thread = threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            proc = subprocess.Popen([BROWSER,'--headless','--disable-gpu','--no-first-run','--use-mock-keychain',
                '--disable-background-networking','--user-data-dir='+str(Path(temp)/'chrome'),
                f'http://127.0.0.1:{server.server_port}/fixture'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            try:
                self.assertTrue(done.wait(32), 'The browser fixture did not finish.')
                self.assertEqual(outcome,['ok'])
                self.assertEqual(len(requests),3)
                request=requests[0]
                self.assertEqual((request['provider'],request['model']),('direct','gpt-6.2-sol'))
                self.assertEqual(request['text'],'Use only this saved passage')
                self.assertEqual(request['scene'],[])
                self.assertNotIn('preview',request)
                self.assertEqual(request['reviewRoom'],request['session'])
                self.assertEqual(requests[1]['text'],request['text'])
                self.assertEqual(requests[1]['originalObjective'],request['text'])
                self.assertIn(rejected['program'],'\n'.join(requests[1]['recent']))
                self.assertEqual(requests[2]['originalObjective'],request['text'])
                self.assertEqual([p['id'] for p in requests[2]['scene']],['transfer'])
                self.assertIn('runs outside the panel','\n'.join(requests[2]['recent']))
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=4)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
                server.shutdown()
                thread.join()
