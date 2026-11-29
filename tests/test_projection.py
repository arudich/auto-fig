import json
import unittest
import numpy as np
from app import events
from projection import components


class ProjectionTests(unittest.TestCase):
    def test_changing_parallel_input_preserves_the_residual(self):
        for axis, initial, offset in [([1,1],[0,2],1), ([-3,4],[6,-8],-.25), ([0,-2],[0,0],0)]:
            axis, initial = np.array(axis), np.array(initial)
            u, n, a, b = components(axis, initial)
            np.testing.assert_allclose(a*u + b*n, initial, atol=1e-12)
            _, _, changed, residual = components(axis, initial + offset*axis)
            self.assertAlmostEqual(changed, a + offset*np.linalg.norm(axis))
            self.assertAlmostEqual(residual, b)
            self.assertAlmostEqual(u @ n, 0)

    def test_gravity_comparison_through_streaming_entry_point(self):
        panel = dict(op='panel', id='forces', kind='projection', title='Gravity', unit='N',
                     cases=[dict(label='Level', axis=[1,0], vector=[0,-10]),
                            dict(label='Inclined', axis=[3,4], vector=[0,-10])])
        command = next(e for e in events([json.dumps(panel)]) if e['type']=='command')
        for label in ['Along axis    0 N','Across axis    -10 N','Along axis    -8 N','Across axis    -6 N']:
            self.assertIn(label, command['svg'])
        panel['cases'][0]['axis'] = [0,0]
        with self.assertRaisesRegex(ValueError, 'nonzero'):
            list(events([json.dumps(panel)]))
