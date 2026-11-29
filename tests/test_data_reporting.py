import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import evaluate_drawer
from evaluation.data_reporting import cases, load_case
from harness import for_turn


class DataReportingTests(unittest.TestCase):
    def test_each_reporter_receives_its_pinned_data_and_draws_from_the_attachment(self):
        def canvas(program):
            return dict(kind='vector', height=240, program=program)

        for name in cases():
            with self.subTest(case=name), TemporaryDirectory() as tmp:
                spec, data, digest = load_case(name)
                def stream(provider, prompt, usage, **options):
                    context = json.loads(prompt)
                    self.assertEqual(context['dataset'], data)
                    self.assertEqual(context['fields'], spec['fields'])
                    self.assertEqual(context['text'], spec['prompt'])
                    self.assertEqual(context['drawing_mode'], 'compact')
                    self.assertNotIn('reference', context)
                    self.assertNotIn('checks', context)
                    self.assertIsNone(options.get('example_png'))
                    self.assertIsNone(options.get('preview_png'))
                    contract = for_turn(prompt)
                    self.assertIn('data.dataset', contract)
                    self.assertIn('Omit the original rows', contract)
                    first_array = next(k for k, v in data.items() if isinstance(v, list))
                    if name == 'old-faithful-density':
                        block = dict(canvas("""
                            const grid = fig.grid([20,20,w-40,196],75,75);
                            data.density.forEach((row,i)=>row.forEach((value,j)=>{
                                grid.cell(74-i,j, '', value>1000000?'#2779aa':'#15334c');
                            }));
                        """), data={'$ref':'dataset'})
                        out = dict(kind='composition', rows=[['plot']], blocks={'plot':block})
                    else:
                        out = canvas(f'fig.text(500,80,data.dataset.{first_array}.length)')
                    yield json.dumps(dict(out, op='panel', id='main', headline='Read the Measured Data'))
                    usage({'output_tokens':35})

                argv = ['evaluate_drawer.py', '--data-case', name, '--out', tmp]
                with patch.object(sys, 'argv', argv), patch('evaluate_drawer.stream_http',stream), patch('evaluate_drawer.export'):
                    evaluate_drawer.main()
                file, = Path(tmp).glob('*.json')
                record = json.loads(file.read_bytes())
                self.assertEqual(record['datasetSha256'], digest)
                self.assertIsNone(record.get('previewSha256'))
                self.assertEqual(record['commands'][0]['data']['dataset'],data)
                self.assertEqual(len(record['panels']), 1)
                self.assertEqual(record['usage']['output_tokens'],35)
