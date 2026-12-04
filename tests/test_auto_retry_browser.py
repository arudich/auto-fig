"""The review room shows a first figure, says that it is being drawn once more, and saves the better figure.

This runs the real draw turn. Only the model is replaced: it answers each request with a saved program.
"""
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
import draw_history
import review_studio

BROWSER = browser_executable()
CARD = "fig.rect({x:20,y:20,width:300,height:200,stroke:colors.neutral.ink,fill:'none'});"
CLEAN = dict(op='panel', id='main', kind='vector', height=260, headline='Split One Point',
             program=CARD + "fig.text(40,60,'P: 33% Blue',18,colors.blue,'start','bold');")
LONG = dict(CLEAN, headline='A Headline That Runs Far Past the Fifty Characters One Line Holds')
BROKEN = dict(CLEAN, program=CARD + "fig.text(40,60,'P: NaN% Blue',18,colors.blue,'start','bold');")
REVISED = dict(CLEAN, headline='Split One Point in Two', program=CARD + "fig.text(40,60,'P: 67% Orange',18,colors.orange,'start','bold');")
PAGE = """<!doctype html><iframe id="view" width="1300" height="900"></iframe><script type="module">
const view=document.getElementById('view'),get=id=>view.contentDocument?.getElementById(id);
const wait=ms=>new Promise(r=>setTimeout(r,ms));
async function until(fn){for(let i=0;i<240;i++){if(fn())return;await wait(50)}
  throw Error('Timeout: '+fn.toString()+' | '+get('newStatus')?.textContent+' | '+get('status')?.textContent+' | '+get('attempt')?.textContent);}
try{
  view.src='/';
  await until(()=>get('studioStartup')?.hidden&&get('drawFirst')?.disabled===false);
  get('newFigure').open=true;
  get('newPrompt').value='Show how one point is split.';
  get('startFigure').requestSubmit();
  // The first figure is on screen while the redraw runs.
  await until(()=>!get('firstLive').hidden&&get('firstLive').querySelector('image')&&
                  get('newStatus').textContent.includes('The machine check found 1 defect. Sol is drawing the figure once more'));
  await fetch('/continue',{method:'POST'});
  await until(()=>get('figure')?.naturalWidth>0&&get('versions')?.querySelectorAll('button').length===1);
  if(!get('attempt').hidden)throw Error('The redrawn first figure was saved with a failure: '+get('attempt').textContent);
  // A later request in the same room is checked and redrawn in the same way.
  const words=get('words');words.value='Revise as described.';words.dispatchEvent(new Event('input'));get('revise').click();
  await until(()=>get('status').textContent.includes('The machine check found 1 defect. Sol is drawing the figure once more'));
  await fetch('/continue',{method:'POST'});
  await until(()=>get('versions').querySelectorAll('button').length===2&&!get('revise').disabled);
  if(!get('attempt').hidden)throw Error('The redrawn revision was saved with a failure: '+get('attempt').textContent);
  await fetch('/finished',{method:'POST',body:'ok'});
}catch(error){await fetch('/finished',{method:'POST',body:error.message});}
</script>"""


@unittest.skipUnless(BROWSER, browser_unavailable())
class AutoRetryBrowserTests(unittest.TestCase):
    def test_a_first_figure_and_a_later_revision_are_each_redrawn_once_and_saved(self):
        done, outcome, prompts, gate = threading.Event(), [], [], threading.Semaphore(0)
        answers = [LONG, CLEAN, BROKEN, REVISED]

        def stream(provider, prompt, usage, **options):
            prompts.append(json.loads(prompt))
            call = len(prompts)
            if call % 2 == 0:
                gate.acquire(timeout=15)   # The page has shown that a redraw is under way.
            yield json.dumps(answers[call - 1])

        class Fixture(Handler):
            def log_message(self, *_):
                pass

            def do_GET(self):
                if self.path == '/api/status':
                    return self.reply(dict(name='Auto Fig', connected=True, defaultModel='gpt-6.2-sol'))
                if self.path == '/fixture':
                    self.send_response(200)
                    self.send_header('Content-Type', 'text/html; charset=utf-8')
                    self.end_headers()
                    self.wfile.write(PAGE.encode())
                    return
                return super().do_GET()

            def do_POST(self):
                if self.path in ('/continue', '/finished'):
                    body = self.rfile.read(int(self.headers.get('Content-Length') or 0)).decode()
                    self.send_response(204)
                    self.end_headers()
                    if self.path == '/continue':
                        gate.release()
                    else:
                        outcome.append(body)
                        done.set()
                    return
                return super().do_POST()

        with TemporaryDirectory() as temp, ThreadingHTTPServer(('127.0.0.1', 0), Fixture) as server:
            environment = patch.dict(os.environ, {'AUTOFIG_REVIEW_DB': str(Path(temp) / 'reviews.sqlite')})
            sync, model = patch('project_exports.sync_reviews'), patch('app.stream_http', side_effect=stream)
            for item in (environment, sync, model):
                item.start()
                self.addCleanup(item.stop)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            proc = subprocess.Popen([BROWSER, '--headless', '--disable-gpu', '--no-first-run', '--use-mock-keychain',
                                     '--disable-background-networking', '--user-data-dir=' + str(Path(temp) / 'chrome'),
                                     f'http://127.0.0.1:{server.server_port}/fixture'],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                self.assertTrue(done.wait(60), 'The browser fixture did not finish.')
                self.assertEqual(outcome, ['ok'])
                self.assertEqual(len(prompts), 4)
                self.assertEqual(prompts[1]['recent'], ['The headline has 65 characters. One line holds 50. Make it shorter.'])
                self.assertEqual(prompts[1]['originalObjective'], 'Show how one point is split.')
                self.assertEqual(prompts[2]['text'], 'Revise as described.')
                self.assertIn('shows a value that the program did not compute', prompts[3]['recent'][0])
                self.assertEqual(prompts[3]['originalObjective'], 'Show how one point is split.')
                with review_studio.database() as db:
                    scenes = [json.loads(row['scene'])[0] for row in db.execute('SELECT scene FROM revisions ORDER BY rowid')][-2:]   # After the seeded rooms.
                    draws = [json.loads(row['stream'])['events'] for row in db.execute('SELECT stream FROM studio_draws ORDER BY rowid')]
                # Each saved revision holds the redrawn figure, and each draw keeps both attempts.
                self.assertEqual([scene['headline'] for scene in scenes], ['Split One Point', 'Split One Point in Two'])
                self.assertIn('67% Orange', scenes[1]['program'])
                for events in draws:
                    self.assertEqual([event['type'] for event in events], ['command', 'retry', 'command', 'retry'])
                    self.assertEqual(events[-1]['kept'], 'retry')
                # The reader: "I should always have the option of seeing the history of the ... auto development of a particular image".
                with review_studio.database() as db:
                    room = db.execute('SELECT room FROM studio_draws').fetchone()['room']
                with patch.object(draw_history, 'CACHE', Path(temp) / 'history'):
                    told = draw_history.study(room)
                    steps = told['runs']
                    self.assertEqual([(r['prompt'], r['arm'], r['figure'], r['hasPng'], r['kept']) for r in steps],
                                     [('Figure 1', 'first', True, True, None), ('Figure 1', 'auto', True, True, True),
                                      ('Figure 2', 'first', True, True, None), ('Figure 2', 'auto', True, True, True)])
                    self.assertEqual(draw_history.png(steps[0]['png'])[:8], b'\x89PNG\r\n\x1a\n')
                # Figure 1: the long headline is outlined in the first draw and counted as fixed in the redraw.
                self.assertEqual(([m['kind'] for m in steps[0]['marks']], [t['status'] for t in steps[1]['outcome']['then']], steps[1]['outcome']['new']),
                                 (['headline'], ['fixed'], []))
                self.assertEqual(steps[1]['reported'], ['The headline has 65 characters. One line holds 50. Make it shorter.'])
                self.assertEqual((steps[2]['passage'], [m['kind'] for m in steps[2]['marks']], steps[3]['marks']), ('Revise as described.', ['value'], []))
                self.assertTrue(told['history'] and told['notes']['fixedArms'] == ['first', 'auto'])
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=4)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
                server.shutdown()
                thread.join()


if __name__ == '__main__':
    unittest.main()
