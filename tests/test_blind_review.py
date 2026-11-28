import io
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PIL import Image, PngImagePlugin
from evaluation.blind import review


class BlindReaderTests(unittest.TestCase):
    def test_request_contains_pixels_and_rubric_only(self):
        with TemporaryDirectory() as folder:
            png = Path(folder)/'private-prompt-accepted.png'
            meta = PngImagePlugin.PngInfo()
            meta.add_text('description', 'private reference solution')
            Image.new('RGB',(4,3),'red').save(png,pnginfo=meta)
            target = png.with_suffix('.json')
            answer = dict(likelyPrompt='Question', mechanism='Mechanism', visibleTrace='Trace',
                          ambiguity='None', ratings={k:dict(score=3,reason='Visible') for k in review.DIMENSIONS})
            with patch.object(review,'stream_http',return_value=iter([json.dumps(answer)])) as api:
                result = review.run(png,'sol',target,'fixed rubric')
                _,question,_ = api.call_args.args
                args = api.call_args.kwargs
                self.assertEqual(question,review.QUESTION)
                self.assertEqual(args['instructions_override'],'fixed rubric')
                with Image.open(io.BytesIO(args['preview_png'])) as im:
                    self.assertEqual(im.getpixel((0,0)),(255,0,0,255))
                    self.assertFalse(im.info)
                self.assertEqual(result['status'],'complete')
                with self.assertRaises(FileExistsError):
                    review.run(png,'sol',target,'fixed rubric')
                self.assertEqual(api.call_count,1)

    def test_invalid_rating_is_not_a_negative_vote(self):
        ratings={k:dict(score=2,reason='Readable') for k in review.DIMENSIONS}
        ratings['mechanism']['score']=True
        with self.assertRaises(ValueError):
            review.validate(json.dumps(dict(likelyPrompt='q',mechanism='m',visibleTrace='v',ambiguity='a',ratings=ratings)))
