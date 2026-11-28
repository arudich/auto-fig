import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PIL import Image
from evaluation.human import capture


class HistoricalEvidenceTests(unittest.TestCase):
    def test_capture_ignores_model_text_and_imports_only_new_human_turns(self):
        with TemporaryDirectory() as directory, patch.object(capture,'HERE',Path(directory)/'reviews'):
            path=Path(directory)/'session.jsonl'
            events=[dict(type='session_meta',payload=dict(cwd=str(capture.ROOT),id='test',source='vscode'))]
            def message(role,text):
                return dict(type='response_item',timestamp='test-time',payload=dict(role=role,
                            content=[dict(type='input_text',text=text)]))
            events.extend([message('user','Attach the label to the point.'),message('assistant','Private inference'),
                           message('user','<environment_context>context</environment_context>')])
            path.write_text(''.join(json.dumps(e)+'\n' for e in events))
            capture.capture(path)
            path.write_text(path.read_text()+json.dumps(message('user','This is easier to follow.'))+'\n')
            capture.capture(path)
            capture.capture(path)
            rows=[json.loads(s) for s in (capture.HERE/'transcripts/test.jsonl').read_text().splitlines()]
            self.assertEqual([r['id'] for r in rows],['test-001','test-003'])
            self.assertEqual([r['text'] for r in rows],['Attach the label to the point.','This is easier to follow.'])

    def test_snapshot_survives_overwrite_and_refuses_rebinding(self):
        with TemporaryDirectory() as directory:
            root=Path(directory)
            with patch.object(capture,'ROOT',root), patch.object(capture,'HERE',root/'reviews'):
                capture.save(capture.HERE/'evidence.json',{})
                png=root/'figure.png'
                Image.new('RGB',(8,4),'blue').save(png)
                first=png.read_bytes()
                capture.snapshot('before',png)
                Image.new('RGB',(8,4),'red').save(png)
                capture.snapshot('after',png)
                with self.assertRaises(ValueError):
                    capture.snapshot('before',png)
                registry=json.loads((capture.HERE/'evidence.json').read_text())
                self.assertEqual((root/registry['before']['path']).read_bytes(),first)
                self.assertNotEqual(registry['before']['sha256'],registry['after']['sha256'])
