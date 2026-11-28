import json
import unittest

import numpy as np

from app import events
from butterfly import fft_pair
from curvature_view import curvature_trace


class AdvancedMechanisms(unittest.TestCase):
    def test_two_frequency_bins_match_full_dft(self):
        rng = np.random.default_rng(19)
        for n in (4, 8, 16):
            samples = rng.normal(size=n).tolist()
            spectrum = np.fft.fft(samples)
            for k in range(n//2):
                np.testing.assert_allclose(fft_pair(samples, k)[-2:], spectrum[[k, k+n//2]])
        self.assertEqual(fft_pair([1, 0, 0, 0], 0)[-2:], (1, 1))

    def test_one_tone_reinforces_one_bin_and_cancels_the_paired_bin(self):
        from figures import render
        samples = np.cos(2*np.pi*np.arange(8)/8).tolist()
        even, _, rotated, first, second = fft_pair(samples, 1)
        np.testing.assert_allclose([even, rotated, first, second], [2, 2, 4, 0], atol=1e-12)
        svg = render(dict(kind='butterfly', title='One cosine', samples=samples, k=1))
        for label in ('Sample x[n]', 'Weight at frequency 1', 'Weight at frequency 5', 'Arrow length  4', 'Arrow length  0'):
            self.assertIn(label, svg)

    def test_each_frequency_pair_uses_its_own_two_sums(self):
        samples = [4,2,1.5,1,2,4,3.5,3]
        spectrum = np.fft.fft(samples)
        for k in (1,2):
            even, _, odd, first, partner = fft_pair(samples,k)
            weighted = samples * np.exp(-2j*np.pi*k*np.arange(8)/8)
            np.testing.assert_allclose([even,odd],[sum(weighted[::2]),sum(weighted[1::2])])
            np.testing.assert_allclose([first,partner],spectrum[[k,k+4]])
        even2, _, odd2, _, _ = fft_pair(samples,2)
        np.testing.assert_allclose([even2,odd2],[1,-2j],atol=1e-12)

    def test_two_passes_match_dense_inverse_bfgs_updates(self):
        spec = dict(matrix=[[5,1],[1,1]], path=[[2,1],[1.2,.8],[.7,.5]])
        _, _, steps, changes, gradient, _, gamma, forward = curvature_trace(spec)
        inverse = gamma*np.eye(2)
        for s, y in zip(steps, changes):
            rho = 1/(s@y)
            factor = np.eye(2) - rho*np.outer(s,y)
            inverse = factor@inverse@factor.T + rho*np.outer(s,s)
        np.testing.assert_allclose(forward[-1], inverse@gradient)
        self.assertLess(gradient @ -forward[-1], 0)

    def test_wrapped_values_reach_both_scene_and_drawing(self):
        from figures import render
        data = dict(matrix=[[1,0],[0,16]], path=[[-2,1],[-1,1.5],[0,1.2]])
        panel = dict(op='panel', id='m', kind='curvature', title='Compare directions', data=data)
        first = next(events([json.dumps(panel)]))
        self.assertEqual(first['command']['path'], data['path'])
        self.assertIn('(0, 19.2)', render(panel))
        with self.assertRaisesRegex(ValueError, 'Conflicting'):
            render(dict(panel, matrix=[[1,0],[0,9]]))

    def test_invalid_examples_are_rejected(self):
        with self.assertRaises(ValueError):
            fft_pair([1,2,3,4], 2)
        with self.assertRaises(ValueError):
            curvature_trace(dict(matrix=[[1,2],[2,1]],path=[[1,1],[0,1],[2,2]]))
