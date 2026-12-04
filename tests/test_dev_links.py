"""A few fixed links stay open in the reader's browser while the pages behind them change."""
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import threading
import unittest
from unittest.mock import patch
from urllib.request import urlopen

from app import Handler
from browser_runtime import browser_executable, browser_unavailable
import dev_links

BROWSER = browser_executable()
# The reader's tab is the frame "tab". It stays at /1 while the link is pointed at one page, then at another.
PAGE = """<!doctype html><meta charset=utf-8><iframe id=tab src="/1" width=1200 height=800></iframe><script>
const tab=document.getElementById('tab'),wait=ms=>new Promise(r=>setTimeout(r,ms));
const inner=()=>tab.contentDocument?.getElementById('view')?.contentWindow;
const at=()=>{try{return inner().location.pathname+inner().location.search}catch{return ''}};
async function until(fn,what){for(let i=0;i<300;i++){if(fn())return;await wait(50)}throw Error('Timeout: '+what+' | '+at())}
const point=(target,label)=>fetch('/point',{method:'POST',body:JSON.stringify({target,label})});
(async()=>{try{
 const found={};
 await until(()=>at()==='/first.html?x=1'&&inner().document.getElementById('note'),'first page');
 found.first=[tab.contentDocument.title,tab.contentWindow.location.pathname,[...tab.contentDocument.querySelectorAll('#links a')].map(a=>a.textContent+(a.className?'*':''))];
 await point('second.html','Second page');
 await until(()=>at()==='/second.html'&&inner().document.getElementById('note'),'second page by itself');
 found.second=[tab.contentDocument.title,tab.contentWindow.location.pathname];
 inner().document.getElementById('note').value='The reader is typing.';
 await point('first.html?x=2','Third page');
 await until(()=>!tab.contentDocument.getElementById('newer').hidden,'the notice');
 await wait(2500);
 found.typing=[at(),tab.contentDocument.getElementById('newer').textContent,inner().document.getElementById('note').value];
 tab.contentDocument.querySelector('#newer button').click();
 await until(()=>at()==='/first.html?x=2','third page after the button');
 found.third=[tab.contentDocument.title,tab.contentDocument.getElementById('newer').hidden];
 await fetch('/finished',{method:'POST',body:JSON.stringify(found)});
}catch(e){await fetch('/finished',{method:'POST',body:JSON.stringify({error:e.message})})}})();
</script>"""
INNER = b'<!doctype html><meta charset=utf-8><title>Inner</title><textarea id=note></textarea>'


class RecordTests(unittest.TestCase):
    def test_a_link_points_at_a_page_of_this_site_and_keeps_its_earlier_pages(self):
        with TemporaryDirectory() as temp, patch.object(dev_links, 'FILE', Path(temp) / 'links.json'):
            self.assertEqual(dev_links.slots(), {})
            dev_links.point(1, '/ablation.html?study=pipeline-2#heap', ' The second\n sample ')
            first = dev_links.slots()['1']
            self.assertEqual((first['target'], first['label'], first['before']), ('ablation.html?study=pipeline-2#heap', 'The second sample', []))
            self.assertEqual(dev_links.point('1', 'ablation.html?study=pipeline-2#heap', 'The second sample')['1'], first)   # Nothing changed: the open tab stays.
            for n in range(5):
                dev_links.point('1', f'review.html?room=r{n}', f'Room {n}')
            now = dev_links.slots()['1']
            self.assertEqual((now['target'], [b['label'] for b in now['before']]), ('review.html?room=r4', ['Room 3', 'Room 2', 'Room 1']))
            for slot, target, label in (('0', 'review.html', 'Room'), ('12', 'review.html', 'Room'), ('2', 'https://example.com/', 'Elsewhere'),
                                        ('2', '//example.com/x', 'Elsewhere'), ('2', '../Todos.md', 'Notes'), ('2', 'a//b.html', 'Odd'),
                                        ('2', '1', 'A link to a link'), ('2', 'javascript:alert(1)', 'Code'), ('2', 'review.html', ' ')):
                with self.subTest(target=target, slot=slot), self.assertRaises(ValueError):
                    dev_links.point(slot, target, label)
            self.assertEqual(list(dev_links.slots()), ['1'])

    def test_the_rooms_link_to_its_drawing_history_opens_in_the_same_tab(self):
        # The reader: "my Open tabs are getting super cluttered". The history page has a link back to the room, and the room keeps the draft.
        page = (Path(__file__).parents[1] / 'web/review.html').read_text()
        self.assertIn('<a id="drawHistory">How each figure was drawn</a>', page)

    def test_the_server_gives_the_same_page_for_each_link_and_tells_where_the_links_point(self):
        with TemporaryDirectory() as temp, patch.object(dev_links, 'FILE', Path(temp) / 'links.json'), \
                ThreadingHTTPServer(('127.0.0.1', 0), type('Quiet', (Handler,), dict(log_message=lambda *a: None))) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            origin = f'http://127.0.0.1:{server.server_port}'
            try:
                dev_links.point(2, 'review.html', 'Review Studio')
                shell = (Path(__file__).parents[1] / 'web/slot.html').read_bytes()
                self.assertEqual([urlopen(origin + '/' + n).read() == shell for n in '129'], [True] * 3)
                told = json.load(urlopen(origin + '/api/slots'))
                self.assertEqual((list(told), told['2']['target'], told['2']['label']), (['2'], 'review.html', 'Review Studio'))
            finally:
                server.shutdown()


@unittest.skipUnless(BROWSER, browser_unavailable())
class TabTests(unittest.TestCase):
    def test_an_open_tab_shows_the_new_page_by_itself_but_not_under_the_readers_words(self):
        # The reader: "use a small number of development [links] so that I can just have a few tabs open that we're kind of cycling between".
        finished, outcome = threading.Event(), []

        class Fixture(Handler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                path = self.path.split('?')[0]
                if path in ('/fixture', '/first.html', '/second.html'):
                    self.send_response(200)
                    self.send_header('Content-Type', 'text/html')
                    self.end_headers()
                    self.wfile.write(PAGE.encode() if path == '/fixture' else INNER)
                    return
                return super().do_GET()

            def do_POST(self):
                body = self.rfile.read(int(self.headers['Content-Length'])).decode()
                self.send_response(204)
                self.end_headers()
                if self.path == '/point':
                    dev_links.point(1, **json.loads(body))
                elif self.path == '/finished':
                    outcome.append(body)
                    finished.set()

        with TemporaryDirectory() as temp, patch.object(dev_links, 'FILE', Path(temp) / 'links.json'), ThreadingHTTPServer(('127.0.0.1', 0), Fixture) as server:
            dev_links.point(1, 'first.html?x=1', 'First page')
            dev_links.point(3, 'second.html', 'An older page')
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            proc = subprocess.Popen([BROWSER, '--headless', '--disable-gpu', '--no-first-run', '--use-mock-keychain', '--disable-extensions',
                                     '--disable-background-networking', '--user-data-dir=' + temp + '/profile',
                                     f'http://127.0.0.1:{server.server_port}/fixture'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                self.assertTrue(finished.wait(60), 'Browser did not finish')
                found = json.loads(outcome[0])
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=4)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
                server.shutdown()
                thread.join()
        self.assertNotIn('error', found)
        self.assertEqual(found['first'], ['1 · First page', '/1', ['1First page*', '3An older page']])
        self.assertEqual(found['second'], ['1 · Second page', '/1'])   # The tab's address did not change; its page did.
        self.assertEqual(found['typing'], ['/second.html', 'Newer page: Third pageShow it', 'The reader is typing.'])
        self.assertEqual(found['third'], ['1 · Third page', True])


if __name__ == '__main__':
    unittest.main()
