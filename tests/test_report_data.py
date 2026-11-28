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
