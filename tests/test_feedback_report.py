import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from evaluation.feedback.report import collect, HERE


class FeedbackReportTests(TestCase):
    def test_repetition_counts_sources_separately_from_mentions(self):
        data = collect()
        story = next(t for t in data['themes'] if t['id'] == 'story')
        reviews = {m['review'] for m in story['evidence']}
        self.assertEqual(len(reviews), story['reviews'])
        self.assertGreater(story['mentions'], story['reviews'])
        self.assertIn('T112.03', story['priority'])
        self.assertFalse(any(m['source'] == 'T112.03' for m in story['evidence']))
        self.assertFalse(any(m['source'].startswith('transcript-T') for m in story['evidence']))

    def test_new_exports_surface_without_becoming_confirmed_observations(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p/'transcripts').mkdir()
            (p/'reader-rooms').mkdir()
            (p/'observations.jsonl').write_text('')
            (p/'triage.json').write_text('{}')
            room = {'id':'sample','title':'Sample','feedback':[
                {'id':'new','kind':'request','revision':'r1','value':'Show the progression over time.'},
                {'id':'grade','kind':'decision','revision':'r1','value':'revise'}]}
            (p/'reader-rooms/sample.json').write_text(json.dumps(room))
            (p/'comparison').mkdir()
            exported = {'conversation':{'title':'Example','branches':[{'turns':[
                {'id':'first','input':'Draw it'}, {'id':'followup','batch':'shared','input':'The labels overlap.'}]}]}}
            for name in ('a','b'):
                (p/'comparison'/(name+'.json')).write_text(json.dumps(exported))
            data = collect(p, HERE, p)
            self.assertEqual({i['source'] for i in data['pending']}, {'new','shared'})
            self.assertEqual(len(data['pending']), 2)
            self.assertIn('Visual Story and Reading Order', next(x for x in data['pending'] if x['source']=='new')['suggested'])
            self.assertEqual(data['reviews'], 0)

    def test_study_assessments_reference_the_exact_inspected_record_and_pixels(self):
        from hashlib import sha256
        from evaluation.feedback.report import ROOT
        for intervention in collect()['interventions']:
            for trial in intervention.get('trials', []):
                record = ROOT / trial['record']
                self.assertEqual(sha256(record.read_bytes()).hexdigest(), trial['recordSha256'])
                if trial['image']:
                    self.assertEqual(sha256((ROOT / trial['image']).read_bytes()).hexdigest(), trial['imageSha256'])

    def test_linked_report_and_forbidden_evidence_path(self):
        from http.server import ThreadingHTTPServer
        from threading import Thread
        from urllib.error import HTTPError
        from urllib.request import urlopen
        from app import Handler
        with ThreadingHTTPServer(('127.0.0.1', 0), Handler) as server:
            worker = Thread(target=server.serve_forever, daemon=True)
            worker.start()
            url = 'http://127.0.0.1:' + str(server.server_port)
            try:
                with urlopen(url + '/reports/feedback-audit.png') as response:
                    self.assertEqual(response.read()[:8], b'\x89PNG\r\n\x1a\n')
                with self.assertRaises(HTTPError) as denied:
                    urlopen(url + '/api/feedback/evidence?path=Todos.md')
                self.assertEqual(denied.exception.code, 404)
            finally:
                server.shutdown()
                worker.join()
