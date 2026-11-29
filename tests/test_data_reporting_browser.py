"""Verify reference, suggestion, revision and export navigation in the actual review page."""

from hashlib import sha256
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import threading
import unittest
from unittest.mock import patch

from app import Handler
from browser_runtime import browser_executable, browser_unavailable
from evaluation.data_reporting import cases, load_case, reference_image
import review_studio

BROWSER = browser_executable()
PAGE = """<!doctype html><iframe id="frame" src="/review.html?room=data-penguin-bill-trends" width="1250" height="850"></iframe>
<script>
const frame=document.getElementById('frame');
const el=id=>frame.contentDocument?.getElementById(id);
async function waitFor(check){
  for(let i=0;i<220;i++){
    if(check())return;
    await new Promise(resolve=>setTimeout(resolve,55));
  }
  throw Error('Timed out: '+check.toString()+' · '+el('status')?.textContent);
}
const assert=(condition,message)=>{if(!condition)throw Error(message);};
(async()=>{
  try{
    await waitFor(()=>el('caseProgress')?.textContent==='Case 1 of __CASE_COUNT__' &&
                     el('referenceFigure')?.naturalWidth && el('figure')?.naturalWidth);
    assert(el('casePromptText').textContent.includes('bill length and bill depth'),'Missing original prompt');
    assert(el('version').textContent.includes('Revision 1'),'Missing first draft');
    el('expandReference').click();
    assert(el('zoom').open,'Reference does not expand');
    el('zoomImage').click();
    el('suggest').click();
    await waitFor(()=>el('designReview').querySelector('button') && !el('suggest').disabled);
    el('designReview').querySelector('button').click();
    assert(el('words').value.includes('Show the measured sample.'),'Reviewer suggestion missing from draft');
    el('revise').click();
    await waitFor(()=>el('version').textContent.includes('Revision 2') && !el('revise').disabled);
    assert(!el('referencePanel').hidden,'Reference disappeared during revision');
    const accept=[...el('verdict').querySelectorAll('button')].find(b=>b.textContent==='Slide-ready');
    accept.click();
    await waitFor(()=>el('status').textContent.includes('Grade saved'));
    el('exportNext').click();
    await waitFor(()=>el('caseProgress')?.textContent==='Case 2 of __CASE_COUNT__' && el('referenceFigure')?.naturalWidth);
    assert(el('previousCase').href.endsWith('room=data-penguin-bill-trends'),'Previous case link missing');
    await fetch('/finished',{method:'POST',body:'ok'});
  }catch(error){await fetch('/finished',{method:'POST',body:error.message});}
})();
</script>"""


@unittest.skipUnless(BROWSER, browser_unavailable())
class DataReportingBrowserTests(unittest.TestCase):
    def test_reference_and_data_persist_through_a_suggested_revision_then_export_and_next(self):
        finished = threading.Event()
        outcome, exports = [], []
        name = 'penguin-bill-trends'
        spec, dataset, digest = load_case(name)

        class Fixture(Handler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                if self.path == '/fixture':
                    self.send_response(200)
                    self.send_header('Content-Type','text/html')
                    self.end_headers()
                    self.wfile.write(PAGE.replace('__CASE_COUNT__', str(len(cases()))).encode())
                else:
                    super().do_GET()

            def do_POST(self):
                if self.path == '/finished':
                    outcome.append(self.rfile.read(int(self.headers['Content-Length'])).decode())
                    self.send_response(204)
                    self.end_headers()
                    finished.set()
                else:
                    super().do_POST()

        def stream(provider, prompt, usage, **options):
            context = json.loads(prompt)
            self.assertEqual(context['dataset'], dataset)
            self.assertEqual(context['originalObjective'], spec['prompt'])
            self.assertEqual(context['drawing_mode'], 'compact')
            self.assertNotIn('dataset', context['scene'][0]['data'])
            self.assertIn('Show the measured sample.', context['text'])
            yield json.dumps(dict(op='panel',id='main',kind='vector',height=240,
                                  headline='Count the Bill Measurements',
                                  program="fig.text(500,105,'Plotted observations: '+data.dataset.points.length,25)"))

        def save(data):
            self.assertEqual(data, {'kind':'review','room':'data-'+name})
            exports.append(review_studio.get(data['room'], export=True))
            return {'path':'review/test.json'}

        suggestion = dict(decision='revise', trace='Bill measurements', observation='The sample is implicit',
                          instruction='Show the measured sample.', preserve='The measured trend.')
        with TemporaryDirectory() as tmp, patch.dict(os.environ,{'AUTOFIG_REVIEW_DB':str(Path(tmp)/'reviews.sqlite')}), \
                patch('project_exports.sync_reviews'), patch('project_exports.from_web',side_effect=save), \
                patch('visual_review.review',return_value=suggestion), patch('app.stream_http',side_effect=stream):
            with ThreadingHTTPServer(('127.0.0.1',0),Fixture) as server:
                thread=threading.Thread(target=server.serve_forever,daemon=True)
                thread.start()
                proc=subprocess.Popen([BROWSER,'--headless','--disable-gpu','--no-first-run','--use-mock-keychain',
                                       '--disable-extensions','--disable-background-networking',
                                       '--user-data-dir='+tmp+'/profile',
                                       f'http://127.0.0.1:{server.server_port}/fixture'],
                                      stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                try:
                    self.assertTrue(finished.wait(45),'Browser did not finish.')
                    self.assertEqual(outcome,['ok'])
                    record, = exports
                    self.assertEqual(record['dataCase']['datasetSha256'],digest)
                    self.assertEqual(record['dataCase']['referenceSha256'],sha256(reference_image(name)).hexdigest())
                    self.assertEqual(record['revisions'][-1]['scene'][0]['data']['dataset'],dataset)
                    self.assertEqual(record['feedback'][-1]['value'],'slide-ready')
                    self.assertTrue(any(e['kind']=='machine-suggestion-used' for e in record['machineEvents']))
                finally:
                    proc.terminate()
                    proc.wait(timeout=10)
                    server.shutdown()
