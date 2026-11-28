import json
import unittest
from xml.etree import ElementTree

from app import events
from figures import render


class ReportDataTests(unittest.TestCase):
    def test_bound_data_is_literal_and_saved_for_replay(self):
        value="');draw('circle',{r:9});//"
        cmd=dict(op='panel',kind='vector',id='r',title='Ledger',program="fig.text(20,20,data.rows[0]);")
        event=next(events([json.dumps(cmd)],vector_data={'rows':[value]}))
        root=ElementTree.fromstring(event['svg'])
        self.assertEqual(len(root),1)
        self.assertEqual(root[0].text,value)
        self.assertEqual(render(event['command']),event['svg'])

    def test_shorthand_must_be_unambiguous(self):
        good=dict(op='plot',kind='plot',id='p',title='Compare',x='Time',y='Mass',
                  series=[dict(label='Mass',expr='x',domain=[0,1])])
        self.assertEqual(next(events([json.dumps(good)]))['command']['kind'],'plot')
        with self.assertRaises(ValueError):
            next(events([json.dumps(dict(good,kind='tree'))]))

    def test_adding_a_source_retains_published_keys_and_missing_times(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from evaluation.report import records
        common=dict(topic='Example',model='luna',arm='guide',status='complete',scores=None)
        old=dict(common,path='old.json',group='live',first=3,end=4)
        new=dict(common,path='new.json',group='live',status='failed',first=None,end=None)
        replay=dict(common,path='replay.json',group='offline replays',first=.025,end=.03)
        with TemporaryDirectory() as directory, patch.object(records,'OUT',Path(directory)):
            (Path(directory)/'observations.json').write_text(json.dumps([dict(path='old.json',key='R007')]))
            pages=records.atlas_pages([new,old,replay])
        by_path={source['path']:row for page,sources in pages for row,source in zip(page['rows'],sources)}
        self.assertEqual(by_path['old.json']['key'],'R007')
        self.assertEqual(len({row['key'] for row in by_path.values()}),3)
        self.assertIsNone(by_path['new.json']['first'])
        self.assertEqual(pages[-1][0]['maxSeconds'],.05)

    def test_report_evidence_embeds_the_selected_png_at_the_authored_position(self):
        import base64
        import io
        from PIL import Image
        from export_trial import report_art
        memory=io.BytesIO()
        Image.new('RGB',(2,1)).save(memory,format='PNG')
        asset=base64.b64encode(memory.getvalue()).decode('ascii')
        slot=dict(key='Original',x=24,y=50,width=430,height=290)
        panel=dict(kind='vector',title='Comparison',height=420,program="fig.text(10,10,'Compare');",
                   evidenceSlots=[slot])
        root=ElementTree.fromstring(report_art(panel,{'Original':asset}))
        frame=root.find('{http://www.w3.org/2000/svg}image')
        self.assertEqual(frame.get('width'),'430')
        self.assertEqual(frame.get('{http://www.w3.org/1999/xlink}href'),'data:image/png;base64,'+asset)
        keyed=dict(panel,evidenceSlots={'Original':{k:v for k,v in slot.items() if k!='key'}})
        self.assertEqual(report_art(keyed,{'Original':asset}),report_art(panel,{'Original':asset}))
        with self.assertRaises(ValueError):
            report_art(dict(panel,evidenceSlots=[dict(slot,x=800)]),{'Original':asset})
        with self.assertRaises(ValueError):
            report_art(panel,{'Wrong':asset})
