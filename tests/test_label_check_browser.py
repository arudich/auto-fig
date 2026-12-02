"""The studio's label check reports a value that the drawing program failed to compute."""
from http.server import ThreadingHTTPServer
import subprocess
from tempfile import TemporaryDirectory
import threading
import unittest

from app import Handler
from browser_runtime import browser_executable, browser_unavailable

BROWSER=browser_executable()
PAGE="""<!doctype html><meta charset=utf-8><script type=module>
import {checkPanelLayout} from '/label-check.js';
const spec={op:'panel',kind:'vector',id:'main'};
function check(label){
  const art='<svg xmlns="http://www.w3.org/2000/svg" width="600" height="200" viewBox="0 0 600 200">'+
    '<text x="40" y="60" font-size="18">'+label+'</text><text x="40" y="140" font-size="18">Each bar totals 100%.</text></svg>';
  try{checkPanelLayout(spec,art);return 'clear';}catch(error){return error.message;}
}
const found=[check('P: NaN% Blue'),check('Mean NaN°C'),check('0/0 gives NaN, which is not a number'),check('P: 33% Blue')];
fetch('/finished',{method:'POST',body:JSON.stringify(found)});
</script>"""


@unittest.skipUnless(BROWSER,browser_unavailable())
class LabelCheckBrowserTests(unittest.TestCase):
    def test_a_printed_nan_is_reported_and_a_figure_about_nan_is_not(self):
        # Sol's EM storyboard printed "NaN% Blue" for the worked point; nothing in the studio said so.
        import json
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
        with TemporaryDirectory() as tmp,ThreadingHTTPServer(('127.0.0.1',0),Fixture) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            proc=subprocess.Popen([BROWSER,'--headless','--disable-gpu','--no-first-run','--use-mock-keychain',
                   '--disable-extensions','--disable-background-networking','--user-data-dir='+tmp+'/profile',
                   'http://127.0.0.1:'+str(server.server_port)+'/fixture'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            try:
                self.assertTrue(finished.wait(40),'Browser did not finish')
                found=json.loads(outcome[0])
                self.assertIn('“P: NaN% Blue” prints a value that was not computed',found[0])
                self.assertIn('prints a value that was not computed',found[1])
                self.assertEqual(found[2:],['clear','clear'])
            finally:
                proc.terminate()
                try:proc.wait(timeout=4)
                except subprocess.TimeoutExpired:proc.kill();proc.wait()
                server.shutdown();thread.join()


if __name__=='__main__':
    unittest.main()
