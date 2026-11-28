import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from evaluation.drawer import study


class DrawerMemoryTest(unittest.TestCase):
    def test_three_transfer_arms_share_parent_and_only_differ_in_history(self):
        self.assertEqual({study.parent(arm) for arm in ('harness','roots','full')},{'source'})
        self.assertEqual(study.memory('cold'),[])
        self.assertEqual(study.memory('harness'),[])
        self.assertEqual(study.memory('roots'),[p['problem'] for p in study.memory('full')])
        self.assertTrue(all(p['attempts'] for p in study.memory('full')))

    def test_failed_proposal_retains_parent_and_excludes_reserved_tasks(self):
        calls=[]
        def fake_ask(arm,phase,instructions,data,paths):
            calls.append((phase,data))
            return {}
        with TemporaryDirectory() as tmp:
            out=Path(tmp)
            task=next(r for r in study.read(study.HERE/'tasks.json') if r['id']==study.DEVELOP)
            trace=out/'draw.json'
            trace.write_text(json.dumps(dict(prompt=task['prompt'],commands=[],error='Example error')))
            with patch.object(study,'OPT',out),patch.object(study,'draw',return_value=trace),patch.object(study,'ask',fake_ask):
                study.develop(task,'full')
            self.assertEqual([c[0] for c in calls],['proposal'])
            self.assertEqual((out/'full.txt').read_bytes(),(study.HERE/'source.txt').read_bytes())
            self.assertEqual(study.read(out/'full--decision.json')['selected'],'parent')
            packet=json.dumps(calls)
            for row in study.read(study.HERE/'tasks.json'):
                if row['split']=='holdout':
                    self.assertNotIn(row['prompt'],packet)
                    self.assertNotIn(row['criterion'],packet)
