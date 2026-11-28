import json
import unittest
from app import events
import numpy as np
from figures import render
from window_product import calculate


class WindowProductTests(unittest.TestCase):
    def test_sliding_products_use_valid_starts_and_preserve_kernel_order(self):
        signal, weights = [1,3,2,4], [2,-1]
        np.testing.assert_array_equal(calculate(signal,weights,'none')[2],[-1,4,0])
        np.testing.assert_allclose(calculate(signal,weights,'energy')[2],[-.2,.8,0])

    def test_moving_average_compares_a_spike_with_a_sustained_backlog(self):
        signal=[2,2,11,2,2,7,8,8,7,2]
        weights=[1/3]*3
        scores=calculate(signal,weights,'none')[2]
        self.assertAlmostEqual(scores[0],5)
        self.assertAlmostEqual(scores.max(),23/3)
        svg=render(dict(kind='window-product',title='Queue',signal=signal,weights=weights,compareAt=0))
        self.assertIn('Window Starting at 0',svg)
        self.assertIn('7.67',svg)

    def test_equal_responses_and_invalid_windows(self):
        self.assertIn('Window Starting at 1',render(dict(kind='window-product',title='Constant',
                                      signal=[2,2,2],weights=[1,1])))
        with self.assertRaises(ValueError):
            calculate([2,3,4],[0,0],'energy')
        with self.assertRaises(ValueError):
            calculate([2,3,4],[0,1,0],'none')
        with self.assertRaises(ValueError):
            render(dict(kind='window-product',title='Test',signal=[2,3,4],weights=[1,1],compareAt=1))

    def test_named_op_with_descriptive_subtype_still_validates_its_fields(self):
        for op, fields in [('window-product',dict(signal=[1,2,3,4],weights=[.5,.5])),
                           ('array',dict(values=[1,2]))]:
            command=dict(op=op,id='p',title='Example',kind='description',**fields)
            resolved=next(e for e in events([json.dumps(command)]) if e['type']=='command')['command']
            self.assertEqual((resolved['op'],resolved['kind']),('panel',op))
            with self.assertRaises(ValueError):
                list(events([json.dumps(dict(command,kind='plot'))]))
        with self.assertRaises(ValueError):
            list(events([json.dumps(dict(op='window-product',kind='mean',id='p',title='x',signal=[],weights=[]))]))
