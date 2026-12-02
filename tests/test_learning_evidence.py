import json
import unittest
from collections import Counter
from unittest.mock import patch
from xml.etree import ElementTree as ET

from app import events
from browser_runtime import browser_executable, browser_unavailable
from figures import canonical_panel_captions, render
from evaluation.learning.coverage import BANK, assigned_stage, manifest, read
from evaluation.learning.sheet import commands


class LearningEvidenceTests(unittest.TestCase):
    def test_restricted_macos_export_fails_before_launching_the_browser(self):
        from export_trial import export

        record = {'commands': [{'op':'panel','id':'main','kind':'vector','title':'Check'}]}
        with patch('browser_runtime.sys.platform', 'darwin'), \
                patch.dict('browser_runtime.os.environ', {'CODEX_SANDBOX':'seatbelt'}), \
                patch('export_trial.subprocess.Popen') as launch:
            with self.assertRaisesRegex(ValueError, 'outside the restricted macOS worker'):
                export(record, 'unused.png')
            launch.assert_not_called()

    def test_frozen_validation_was_not_in_previously_recorded_bank_attempts(self):
        split = manifest()
        rows = read(BANK)
        self.assertEqual(set(split['assignments']), {r['id'] for r in rows})
        self.assertEqual(Counter(split['assignments'].values()), {'development':60,'validation':20,'test':20})
        reserved = [row for row in rows if assigned_stage(row)=='validation']
        self.assertEqual(set(Counter(row['domain'] for row in reserved).values()), {2})
        exposed = set(split['previouslyExact']) | set(split['previouslyRelated'])
        self.assertFalse(exposed.intersection(row['id'] for row in reserved))
        self.assertEqual({r['id'] for r in rows if r['split']=='holdout'},
                         {r['id'] for r in rows if assigned_stage(r)=='test'})

    def test_native_sheet_yields_at_closing_fence_and_rejects_extra_data(self):
        lines = 'One Figure\n400\n```js\nfig.circle(3,4,2);\n```\n'
        stream = commands(iter(lines + 'extra'))
        self.assertEqual(json.loads(next(stream))['program'], 'fig.circle(3,4,2);')
        with self.assertRaises(ValueError):
            next(stream)
        self.assertEqual(list(commands([lines.rstrip()])), list(commands(iter(lines))))
        for invalid in (lines.replace('400','-1'), lines.replace('js','python'), lines[:-5]):
            with self.assertRaises(ValueError):
                list(commands([invalid]))

    def test_plate_letter_normalization_keeps_the_scene_and_export_portable(self):
        for field in ('title','headline','key'):
            base = dict(op='panel',kind='array',id='p',title='Example',values=[1,2])
            base[field]='Range $r$ costs $5 to $10'
            canonical = canonical_panel_captions(base)
            self.assertEqual(canonical[field], 'Range r costs $5 to $10')
            self.assertEqual(next(e for e in events([json.dumps(base)]) if e['type']=='command')['command'], canonical)
            self.assertIn('$r$', base[field])
            for caption, expected in [('$A=QR$ and $r_{12}$', 'A=QR and r₁₂'),
                                      ('Pressure $P_2$ follows $P_1$', 'Pressure P₂ follows P₁')]:
                base[field] = caption
                self.assertEqual(canonical_panel_captions(base)[field], expected)
                self.assertTrue(render(base))
                self.assertEqual(next(e for e in events([json.dumps(base)]) if e['type']=='command')['command'][field], expected)
            base[field] = '$r$ and $x+y$'
            with self.assertRaisesRegex(ValueError, 'Unicode'):
                list(events([json.dumps(base)]))

    def test_frame_and_pixel_paths_use_their_own_coordinate_systems(self):
        prog = """fig.path([[3,4],[8,12]],'#123456');
        fig.frame([10,20,100,80],[0,10],[0,10]).path([[0,0],[10,10]],'#123456');"""
        svg = ET.fromstring(render(dict(op='panel',id='p',kind='vector',title='Paths',program=prog)))
        points = [node.get('points') for node in svg.findall('.//{*}polyline')]
        self.assertEqual(points,['3.00,4.00 8.00,12.00','10.00,100.00 110.00,20.00'])

    def test_browser_measures_clipped_and_overlapping_labels_without_changing_png(self):
        from pathlib import Path
        import tempfile
        from export_trial import export
        if not browser_executable():
            self.skipTest(browser_unavailable())
        # Each colliding pair sits in a small box, so the renderer cannot move a label clear.
        program="""draw('rect',{x:100,y:70,width:110,height:40,fill:'#eef3f8'});
                   draw('rect',{x:400,y:196,width:100,height:48,fill:'#eef3f8'});
                   fig.text(0,40,'Clipped μ',22); fig.text(150,90,'First',20);
                   fig.text(152,90,'Second',20); fig.text(800,150,'Clear',20);
                   fig.text(450,220,'$x^2$',24); fig.text(450,220,'Term',24);"""
        record=dict(commands=[dict(op='panel',id='main',title='Probe',kind='vector',program=program)])
        with tempfile.TemporaryDirectory() as folder:
            plain=Path(folder)/'plain.png'
            measured=Path(folder)/'measured.png'
            layout={}
            export(record,plain)
            export(record,measured,layout=layout)
            self.assertEqual(plain.read_bytes(),measured.read_bytes())
            row,=layout['panels']
            self.assertEqual(row['clipped'],['Clipped μ'])
            self.assertEqual(set(row['overlaps'][0]),{'First','Second'})
            self.assertIn({'$x^2$', 'Term'}, [set(pair) for pair in row['overlaps']])
            self.assertEqual(row['overlapCount'],2)

    def test_browser_reports_labels_outside_nested_viewports(self):
        from pathlib import Path
        import tempfile
        from export_trial import export
        if not browser_executable():
            self.skipTest(browser_unavailable())
        spec=dict(op='panel',id='main',title='Compare',kind='vector',height=430,
                  views=[{'label':'First'},{'label':'Second'}],viewBounds=[40,45,920,180],
                  fitLabels=False,
                  program="""
                  fig.text(w/2,38,'Inside',20);
                  fig.text(w/2,h+5,'Outside the View',20);
                  """)
        with tempfile.TemporaryDirectory() as folder:
            layout={}
            export({'commands':[spec]},Path(folder)/'nested.png',layout=layout)
            self.assertEqual(layout['panels'][0]['clipped'],['Outside the View']*2)
            fit={}
            export({'commands':[dict(spec,fitLabels=True)]},Path(folder)/'fitted.png',layout=fit)
            self.assertEqual(fit['panels'][0]['clipped'],[])

    def test_stroke_risks_distinguish_dark_intersections_from_grid_lines(self):
        from pathlib import Path
        import tempfile
        from export_trial import export
        if not browser_executable():
            self.skipTest(browser_unavailable())
        spec=dict(op='panel',id='main',kind='vector',title='Stroke Audit',height=220,program="""
            draw('rect',{x:240,y:32,width:180,height:36,fill:'#eef3f8'});
            fig.line([10,50],[900,50],'#253445',2);
            fig.text(330,50,'Over the Path',21);
            fig.line([10,130],[900,130],'#dce5ec',2);
            fig.text(330,130,'Over Light Grid',21);
            fig.line([85,184],[85,242],'#253445',2);
        """)
        with tempfile.TemporaryDirectory() as folder:
            layout={}
            export({'commands':[spec]},Path(folder)/'stroke.png',layout=layout,stroke_audit=True)
            self.assertEqual(layout['panels'][0]['strokeLabelRisks'],
                             [{'text':'Over the Path','primitive':'line'}])
            self.assertEqual(layout['panels'][0]['croppedGeometryCount'],1)
