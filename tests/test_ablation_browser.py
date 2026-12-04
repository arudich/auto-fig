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


MARKED="""<!doctype html><meta charset=utf-8><iframe id=f src="/ablation.html?study=pilot" width=1500 height=900></iframe><script>
const frame=document.getElementById('f'),wait=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{try{
 let doc;
 for(let i=0;i<200;i++){doc=frame.contentDocument;if(doc?.querySelectorAll('.prompt .cell img').length)break;await wait(50);}
 const all=q=>[...doc.querySelectorAll(q)], text=q=>all(q).map(n=>n.textContent), shown=()=>frame.contentWindow.getComputedStyle(doc.querySelector('.cell .marks')).display;
 const found={hover:all('[title]').map(n=>n.title).filter(t=>/enlarge|magnif|zoom/i.test(t)),shownAtStart:shown(),
   first:all('.cell')[0].querySelectorAll('.mark.flagged').length,firstTags:[...all('.cell')[0].querySelectorAll('.mark b')].map(n=>n.textContent),
   redraw:[...all('.cell')[1].querySelectorAll('.mark')].map(n=>n.className+' '+n.textContent),checks:text('.check'),
   rows:text('.places .number'),crops:all('.places .place').map(n=>n.querySelectorAll('.shot.crop .mark').length),notes:text('.places .place p'),
   told:text('.placesbox details li'),pinned:all('.cell').map(n=>n.classList.contains('pin')),summary:all('#summary tr').map(row=>[...row.children].slice(1,4).map(n=>n.textContent))};
 doc.querySelector('.outline-switch.floating').click();
 found.afterSwitch=[shown(),doc.querySelector('.outline-switch.floating').getAttribute('aria-pressed')];
 frame.contentWindow.dispatchEvent(new (frame.contentWindow.KeyboardEvent)('keydown',{key:'o',bubbles:true}));
 found.afterKey=shown();
 all('.cell button')[0].click();
 found.zoomed=[doc.getElementById('zoom').open,doc.querySelectorAll('#zoomShot .mark').length];
 doc.querySelector('#zoomShot img').click();
 found.afterPictureClick=doc.getElementById('zoom').open;
 await fetch('/finished',{method:'POST',body:JSON.stringify(found)});
}catch(e){await fetch('/finished',{method:'POST',body:JSON.stringify({error:e.message})})}})();
</script>"""


TRIES="""<!doctype html><meta charset=utf-8><iframe id=f src="/ablation.html?study=pilot" width=1500 height=900></iframe><script>
const frame=document.getElementById('f'),wait=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{try{
 let doc;
 for(let i=0;i<200;i++){doc=frame.contentDocument;if(doc?.querySelectorAll('.prompt .cell img').length)break;await wait(50);}
 const text=q=>[...doc.querySelectorAll(q)].map(n=>n.textContent);
 const found={heads:text('.prompt .grid:not(.places) .head'),told:text('.tries'),strip:doc.querySelectorAll('.places .place').length,summary:text('#summary tr').slice(1)};
 doc.querySelector('.tries button').click();
 Object.assign(found,{allHeads:text('.prompt .grid:not(.places) .head'),allTold:text('.tries')});
 doc.querySelector('.tries button').click();
 found.again=text('.prompt .grid:not(.places) .head').length;
 await fetch('/finished',{method:'POST',body:JSON.stringify(found)});
}catch(e){await fetch('/finished',{method:'POST',body:JSON.stringify({error:e.message})})}})();
</script>"""


def browse(page,build):
    """Open PAGE beside a study store that BUILD fills, and return what the page reports."""
    finished=threading.Event();outcome=[]
    class Fixture(Handler):
        def log_message(self,*args):pass
        def do_GET(self):
            if self.path=='/fixture':
                self.send_response(200);self.send_header('Content-Type','text/html');self.end_headers();self.wfile.write(page.encode());return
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
        build(store/'pilot')
        with patch.object(library_ablation,'STORE',store),ThreadingHTTPServer(('127.0.0.1',0),Fixture) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            proc=subprocess.Popen([BROWSER,'--headless','--disable-gpu','--no-first-run','--use-mock-keychain',
                   '--disable-extensions','--disable-background-networking','--user-data-dir='+tmp+'/profile',
                   'http://127.0.0.1:'+str(server.server_port)+'/fixture'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            try:
                if not finished.wait(40):
                    raise AssertionError('Browser did not finish')
                return json.loads(outcome[0])
            finally:
                proc.terminate()
                try:proc.wait(timeout=4)
                except subprocess.TimeoutExpired:proc.kill();proc.wait()
                server.shutdown();thread.join()


def save(study,arm,marks=None,**more):
    name='heap--'+arm+'--sol'
    (study/'runs'/(name+'.json')).write_text(json.dumps(dict(prompt='heap',passage='Delete the root of a heap.',arm=arm,model='gpt-6.2-sol',
        commands=[{'op':'panel','kind':'vector','program':''}],rejected=[],totalMs=1000,usage={'output_tokens':10},**more)))
    (study/'figures'/(name+'.png')).write_bytes(PNG)
    if marks:
        (study/'figures'/(name+'.marks.json')).write_text(json.dumps(marks))


@unittest.skipUnless(BROWSER,browser_unavailable())
class AblationBrowserTests(unittest.TestCase):
    def test_an_arm_without_a_built_in_name_is_shown_beside_the_others(self):
        # The reader: "I only see one of each figure". The page dropped the arm drawn with the proposed rule.
        def build(study):
            (study/'notes.json').write_text(json.dumps(dict(armLabels={'equation-rule':'With the equation rule'})))
            for arm in ('studio','equation-rule','before-rules'):
                save(study,arm)
        found=browse(PAGE,build)
        self.assertEqual(found.get('figures'),3,found)
        self.assertEqual(found['heads'][1:],['BEFORE-RULES','WITH THE EQUATION RULE'])
        self.assertIn('With the equation rule',found['summary'])

    def test_flagged_places_are_outlined_and_followed_into_the_redraw(self):
        # The reader: "it's hard for me to tell what defect was flagged and what defect was fixed", "I want to be able to view
        # with and without the outline", "get rid of the hover text" and "let me zoom out with just a click anywhere on the picture".
        flag=lambda kind,label,box:dict(level='soft',kind=kind,labels=[label],box=box,message='The label "'+label+'" is flagged.')
        def build(study):
            # The notes put the first draw first and count the tries of the redraw as one summary row.
            (study/'notes.json').write_text(json.dumps(dict(armOrder=['first','again-b'],armGroups={'again-b':'again'},armLabels={'again':'All redraws'})))
            save(study,'first',dict(defects=[flag('crossed','Shadow',[.1,.2,.3,.3]),flag('slash','a/(b)',[.5,.5,.7,.6])],places=[],headline=None,height=600))
            save(study,'again-b',dict(defects=[flag('slash','a/(b)',[.5,.6,.7,.7]),flag('small','A new note',[.2,.8,.4,.9])],
                                      places=[['Shadow',[.1,.4,.3,.5]]],headline=None,height=600),
                 retryOf='heap--first--sol.json',defects=[],softDefects=['The label "Shadow" is flagged.','The label "a/(b)" is flagged.'])
        found=browse(MARKED,build)
        self.assertNotIn('error',found)
        self.assertEqual((found['hover'],found['shownAtStart']),([],'block'))
        self.assertEqual((found['first'],found['firstTags']),(2,['1','2']))
        self.assertEqual(found['redraw'],['mark fixed 1 ✓','mark left 2','mark new +'])
        self.assertEqual(found['checks'],['2 flaggedby the machine check','1 of 2 fixed1 still flagged · 1 new'])
        # One row for each flagged place and one for the place the redraw added; each cut-out outlines its own place only.
        self.assertEqual((found['rows'],found['crops']),(['1','2','+'],[1,1,1,1,0,1]))
        self.assertEqual(found['notes'],['The label "Shadow" is flagged.','Fixed','The label "a/(b)" is flagged.','Still flagged','NewThe label "A new note" is flagged.'])
        self.assertEqual(found['told'],['The label "Shadow" is flagged.','The label "a/(b)" is flagged.'])
        self.assertEqual(found['summary'],[['Contract','Figure drawn','Flagged places fixed (machine check)'],['first','1 of 1','2 flagged'],['All redraws','1 of 1','1 of 2 · 1 new']])
        self.assertEqual(found['pinned'],[True,False])   # The first draw stays in view when the redraws scroll.
        self.assertEqual((found['afterSwitch'],found['afterKey']),(['none','false'],'block'))
        self.assertEqual((found['zoomed'],found['afterPictureClick']),([True,2],False))

    def test_redraws_with_the_same_check_result_are_shown_once_until_the_reader_asks_for_all(self):
        # The reader: "why am I seeing many versions of "Fixed" images that look the same?  It's showing me many runs after
        # the initial issue is fixed". The tries of one way of redrawing with one result are shown as one figure and a count.
        flag=lambda label,box:dict(level='soft',kind='crossed',labels=[label],box=box,message='The label "'+label+'" is flagged.')
        clean=dict(defects=[],places=[['Shadow',[.1,.4,.3,.5]]],headline=None,height=600)
        def build(study):
            (study/'notes.json').write_text(json.dumps(dict(armOrder=['first','edit-a','edit-b','edit-c','edit-d','whole-a'],
                armGroups={'edit-a':'edit','edit-b':'edit','edit-c':'edit','edit-d':'edit','whole-a':'whole'},armLabels={'edit':'Edit','whole':'Whole'})))
            save(study,'first',dict(defects=[flag('Shadow',[.1,.2,.3,.3])],places=[],headline=None,height=600))
            for arm in ('edit-a','edit-b','edit-d','whole-a'):
                save(study,arm,clean,retryOf='heap--first--sol.json')
            save(study,'edit-c',dict(clean,defects=[flag('Shadow',[.1,.4,.3,.5])]),retryOf='heap--first--sol.json')
        found=browse(TRIES,build)
        self.assertNotIn('error',found)
        # Edit tries A, B and D fixed the place: one figure. Try C left it flagged: its own figure. The other way keeps its own.
        self.assertEqual(found['heads'],['FIRST','EDIT-A+2 more with the same result','EDIT-C','WHOLE-A'])
        self.assertEqual(found['told'],['3 of 5 redraws are shown: for each way of redrawing, one for each different result of the machine check. '
                                        'The other 2 got the same result as the one shown. Show all 5 redraws'])
        self.assertEqual(found['strip'],4)   # The strip of cut-outs has the same columns.
        self.assertIn('Edit4 of 43 of 4',found['summary'][1])   # The summary counts every try: four figures, three with the place fixed.
        self.assertEqual(found['allHeads'],['FIRST','EDIT-A','EDIT-B','EDIT-C','EDIT-D','WHOLE-A'])
        self.assertEqual((found['allTold'],found['again']),(['All 5 redraws are shown. Show one for each result'],4))


if __name__=='__main__':
    unittest.main()
