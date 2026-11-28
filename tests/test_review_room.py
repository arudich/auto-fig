import base64
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import review_studio as rooms
from evaluation.grader.batch import better
from evaluation.grader.prospective import compare
from evaluation.human import capture

class ReviewRoomChecks(unittest.TestCase):
    def test_revision_grades_and_parent_preference_survive_reload(self):
        with TemporaryDirectory() as tmp, patch.dict(os.environ,{'AUTOFIG_REVIEW_DB':str(Path(tmp)/'room.sqlite')}):
            initial=rooms.get('graph-diffusion')['revisions'][0]
            feedback=dict(room='graph-diffusion',id='note',revision='initial',kind='mechanism',value='2')
            rooms.post('feedback',feedback)
            rooms.post('feedback',feedback)
            with self.assertRaises(ValueError):rooms.post('feedback',dict(feedback,value='3'))
            with self.assertRaises(ValueError):rooms.post('feedback',dict(feedback,id='pref',kind='preference',value='current'))
            data=dict(room='graph-diffusion',id='new',parent='initial',text='Make the heat flow clearer',model='test',
                      scene=initial['scene'],png=base64.b64encode(rooms.get('graph-diffusion','initial')).decode())
            rooms.post('revision',data);rooms.post('revision',data)
            rooms.post('feedback',dict(feedback,revision='new',id='pref',kind='preference',value='current'))
            saved=rooms.get('graph-diffusion',export=True)
            self.assertEqual([x['revision'] for x in saved['feedback']],['initial','new'])
            self.assertEqual(saved['revisions'][-1]['png'],data['png'])
            with patch.object(capture,'HERE',Path(tmp)/'human'):
                capture.import_reader_room(saved)
                capture.import_reader_room(saved)
                with self.assertRaises(ValueError):
                    capture.import_reader_room(dict(saved,feedback=[]))
            seal=(datetime.now(timezone.utc)-timedelta(minutes=1)).isoformat()
            newer=(datetime.now(timezone.utc)+timedelta(minutes=1)).isoformat()
            pair=dict(room='graph-diffusion',images=[{'sha256':initial['sha']}] * 2,
                      sealedAt=seal,shadowPreference='after')
            self.assertEqual(compare([pair])[0]['result'],'match')
            self.assertEqual(compare([dict(pair,sealedAt=newer)])[0]['result'],'awaiting reader')
            self.assertEqual(compare([dict(pair,images=[{'sha256':'other'}] * 2)])[0]['result'],'awaiting reader')

    def test_regressing_or_incomplete_grader_is_retained_in_history(self):
        old=dict(match=1,reverse=1,incomplete=0)
        self.assertTrue(better(dict(old,match=3),old))
        self.assertFalse(better(dict(old,match=3,reverse=2),old))
        self.assertFalse(better(dict(old,match=3,incomplete=1),old))
