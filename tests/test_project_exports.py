from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import project_exports as ex

class IntakeTests(unittest.TestCase):
    def test_identical_exports_are_handled_once_and_edits_are_new(self):
        with TemporaryDirectory() as tmp, patch.object(ex,'DEST',Path(tmp)/'exports'):
            payload=dict(schema='autofig.comparison.v1',conversation=dict(id='test',branches=[]))
            def send(at):
                return ex.from_web(dict(kind='comparison',title='../Test',payload=dict(payload,exportedAt=str(at))))
            with ThreadPoolExecutor(max_workers=3) as pool:
                results=list(pool.map(send,range(3)))
            self.assertEqual(len(ex.pending()),1)
            ident=results[0]['id']
            ex.handled(ident,'Inspected the comparison')
            self.assertEqual(send(4)['followup'],'handled')
            payload['conversation']['branches']=[dict(model='luna',preferredTurn='example')]
            new=send(5)
            self.assertEqual(list(ex.pending()),[new['id']])
            self.assertEqual(ex.index()[new['id']]['preferredTurns'],{'luna':'example'})
            self.assertTrue((Path(tmp)/results[0]['path']).is_file())
            self.assertNotEqual(ident,new['id'])

    def test_pending_import_recovers_without_another_export(self):
        with TemporaryDirectory() as tmp, patch.object(ex,'DEST',Path(tmp)/'exports'),patch.object(ex.capture,'HERE',Path(tmp)/'human'):
            data=dict(schema='autofig.reader-room.v1',id='sample',title='Sample',prompt='Example',revisions=[],feedback=[])
            with patch.object(ex.ledger,'publish',side_effect=OSError('disk full')):
                receipt=ex.receive('review','sample',json.dumps(data).encode())
                self.assertEqual(receipt['intake'],'pending')
            with patch.object(ex.ledger,'publish') as publish:
                self.assertEqual(ex.pending()[receipt['id']]['intake'],'indexed')
                self.assertEqual(ex.pending()[receipt['id']]['followup'],'new')
                publish.assert_called_once()

    def test_restart_discovers_file_written_before_index_checkpoint(self):
        with TemporaryDirectory() as tmp,patch.object(ex,'DEST',Path(tmp)):
            raw=ex.encoded({'version':1,'run':{'entries':[{'text':'Draw a curve'}]}})
            with patch.object(ex,'checkpoint',side_effect=OSError('interrupted write')),self.assertRaises(OSError):
                ex.receive('run','curves',raw)
            recovered=ex.pending()[ex.identity('run',raw)]
            self.assertEqual((recovered['intake'],recovered['passages']),('indexed',1))
